package com.acme.bank.domain

import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull

class IbanTest {
    @Test fun `accepts a valid IBAN with spaces`() =
        assertEquals("ES9121000418450200051332", Iban.parse("ES91 2100 0418 4502 0005 1332")?.value)

    @Test fun `rejects wrong check digits`() = assertNull(Iban.parse("ES9221000418450200051332"))

    @Test fun `rejects a malformed string`() = assertNull(Iban.parse("not an iban"))
}
