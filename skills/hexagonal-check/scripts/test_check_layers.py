"""Tests for check_layers.py: small projects in each language, healthy and broken. Run: python -m unittest -v"""
import json
import os
import sys
import tempfile
import textwrap
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_layers  # noqa: E402


def project(files):
    root = tempfile.mkdtemp(prefix="hexcheck-")
    for rel, text in files.items():
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(textwrap.dedent(text))
    return root


def kinds(root, config=None):
    violations, _, _ = check_layers.scan(root, config or check_layers.guess_config(root))
    return sorted((os.path.basename(rel), kind) for rel, _, kind, _ in violations)


KOTLIN = "src/main/kotlin/com/bank/"


class Kotlin(unittest.TestCase):
    def healthy(self):
        return {
            KOTLIN + "domain/Account.kt": "package com.bank.domain\n\nclass Account(val id: String)\n",
            KOTLIN + "application/LoadAccount.kt": """\
                package com.bank.application

                import com.bank.domain.Account

                interface LoadAccount { fun load(id: String): Account }
                """,
            KOTLIN + "adapter/persistence/SqlAccounts.kt": """\
                package com.bank.adapter.persistence

                import com.bank.application.LoadAccount
                import com.bank.domain.Account
                import java.sql.Connection

                class SqlAccounts(val c: Connection) : LoadAccount { override fun load(id: String) = Account(id) }
                """,
            KOTLIN + "adapter/web/AccountController.kt": """\
                package com.bank.adapter.web

                import com.bank.application.LoadAccount

                class AccountController(val load: LoadAccount)
                """,
        }

    def test_a_healthy_project_has_no_violations(self):
        self.assertEqual(kinds(project(self.healthy())), [])

    def test_a_framework_in_the_domain_is_forbidden(self):
        files = self.healthy()
        files[KOTLIN + "domain/Account.kt"] = """\
            package com.bank.domain

            import jakarta.persistence.Entity

            @Entity class Account(val id: String)
            """
        self.assertEqual(kinds(project(files)), [("Account.kt", "forbidden")])

    def test_the_application_cannot_import_an_adapter(self):
        files = self.healthy()
        files[KOTLIN + "application/Transfer.kt"] = """\
            package com.bank.application

            import com.bank.adapter.persistence.SqlAccounts

            class Transfer(val accounts: SqlAccounts)
            """
        self.assertEqual(kinds(project(files)), [("Transfer.kt", "direction")])

    def test_an_adapter_cannot_call_another_adapter(self):
        files = self.healthy()
        files[KOTLIN + "adapter/web/AccountController.kt"] = """\
            package com.bank.adapter.web

            import com.bank.adapter.persistence.SqlAccounts

            class AccountController(val accounts: SqlAccounts)
            """
        self.assertEqual(kinds(project(files)), [("AccountController.kt", "adapter-to-adapter")])

    def test_the_domain_cannot_import_the_application(self):
        files = self.healthy()
        files[KOTLIN + "domain/Rules.kt"] = "package com.bank.domain\n\nimport com.bank.application.LoadAccount\n"
        self.assertEqual(kinds(project(files)), [("Rules.kt", "direction")])

    def test_tests_are_excluded_by_default(self):
        files = self.healthy()
        files["src/test/kotlin/com/bank/domain/AccountTest.kt"] = \
            "package com.bank.domain\n\nimport com.bank.adapter.persistence.SqlAccounts\n"
        self.assertEqual(kinds(project(files)), [])


class Lines(unittest.TestCase):
    def test_a_violation_points_at_the_line_of_the_import(self):
        root = project({"src/domain/Account.kt": "package bank.domain\n\nimport java.util.UUID\n"
                                                 "import jakarta.persistence.Entity\n"})
        violations, _, _ = check_layers.scan(root, check_layers.guess_config(root))
        self.assertEqual([(v[1], v[2]) for v in violations], [(4, "forbidden")])


class Java(unittest.TestCase):
    def test_static_imports_and_spring_in_the_domain(self):
        root = project({
            "src/main/java/acme/domain/Price.java": """\
                package acme.domain;

                import static acme.application.Fees.FEE;
                import org.springframework.stereotype.Component;

                @Component public class Price {}
                """,
            "src/main/java/acme/application/Fees.java": "package acme.application;\n\npublic class Fees {}\n",
        })
        self.assertEqual(kinds(root), [("Price.java", "direction"), ("Price.java", "forbidden")])


class TypeScript(unittest.TestCase):
    def test_relative_imports_are_resolved_and_express_is_forbidden_in_the_domain(self):
        root = project({
            "src/domain/order.ts": "import express from 'express';\nexport class Order {}\n",
            "src/application/placeOrder.ts": "import { Order } from '../domain/order';\n"
                                             "import { SqlOrders } from '../adapters/db/sqlOrders';\n",
            "src/adapters/db/sqlOrders.ts": "import { Order } from '../../domain/order';\nexport class SqlOrders {}\n",
            "src/adapters/http/routes.ts": "const orders = require('../db/sqlOrders');\n",
        })
        self.assertEqual(kinds(root), [("order.ts", "forbidden"), ("placeOrder.ts", "direction"),
                                       ("routes.ts", "adapter-to-adapter")])


class Python(unittest.TestCase):
    def test_absolute_and_relative_imports(self):
        root = project({
            "shop/__init__.py": "",
            "shop/domain/__init__.py": "",
            "shop/domain/cart.py": "from sqlalchemy import Column\n",
            "shop/application/__init__.py": "",
            "shop/application/checkout.py": "from ..domain.cart import Cart\nfrom shop.adapters.db.repo import Repo\n",
            "shop/adapters/__init__.py": "",
            "shop/adapters/db/__init__.py": "",
            "shop/adapters/db/repo.py": "from shop.domain.cart import Cart\n",
        })
        self.assertEqual(kinds(root), [("cart.py", "forbidden"), ("checkout.py", "direction")])


class CSharp(unittest.TestCase):
    def test_namespaces_and_entity_framework_in_the_domain(self):
        root = project({
            "src/Domain/Invoice.cs": "using Microsoft.EntityFrameworkCore;\nnamespace Bank.Domain;\npublic class Invoice {}\n",
            "src/Application/Pay.cs": "using Bank.Domain;\nnamespace Bank.Application;\npublic class Pay {}\n",
            "src/Infrastructure/Persistence/Db.cs": "using Bank.Application;\nnamespace Bank.Infrastructure.Persistence;\n",
        })
        self.assertEqual(kinds(root), [("Invoice.cs", "forbidden")])


class Names(unittest.TestCase):
    def test_spanish_names_misspellings_and_a_ddd_interfaces_layer_are_recognised(self):
        root = project({
            "src/main/kotlin/acme/dominio/Producto.kt": "package acme.dominio\n\nclass Producto\n",
            "src/main/kotlin/acme/aplicacion/Listar.kt": "package acme.aplicacion\n\nimport acme.dominio.Producto\n",
            "src/main/kotlin/acme/infraestructure/persistence/Repo.kt":
                "package acme.infraestructure.persistence\n\nimport acme.dominio.Producto\n",
            "src/main/kotlin/acme/interfaces/rest/Api.kt":
                "package acme.interfaces.rest\n\nimport acme.infraestructure.persistence.Repo\n",
        })
        violations, unassigned, counts = check_layers.scan(root, check_layers.guess_config(root))
        self.assertEqual(unassigned, [])
        self.assertEqual([(os.path.basename(v[0]), v[2]) for v in violations], [("Api.kt", "adapter-to-adapter")])


class Config(unittest.TestCase):
    def test_an_explicit_config_and_a_recorded_trade_off(self):
        root = project({
            "src/main/java/acme/core/Rule.java": "package acme.core;\n\nimport org.springframework.stereotype.Service;\n",
            "src/main/java/acme/web/Api.java": "package acme.web;\n\nimport acme.core.Rule;\n",
        })
        config = {"layers": [
            {"name": "domain", "match": ["acme/core"], "may_depend_on": [], "forbidden_imports": []},
            {"name": "adapter:web", "match": ["acme/web"], "may_depend_on": ["domain"]}]}
        self.assertEqual(kinds(root, config), [])

    def test_write_config_then_use_it(self):
        root = project({"src/domain/a.ts": "export const a = 1;\n"})
        self.assertEqual(check_layers.main([root, "--write-config"]), 0)
        with open(os.path.join(root, "hexagonal.json"), encoding="utf-8") as f:
            self.assertIn("domain", [l["name"] for l in json.load(f)["layers"]])
        self.assertEqual(check_layers.main([root, "--config", os.path.join(root, "hexagonal.json")]), 0)


if __name__ == "__main__":
    unittest.main()
