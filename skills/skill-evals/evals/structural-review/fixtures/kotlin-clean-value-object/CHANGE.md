# Change: validate the IBAN when opening an account

Opening an account with a malformed IBAN was accepted and failed later, at the first transfer. The IBAN is
now a value object validated on creation (length, country code, mod-97 check digits); the use case returns
`InvalidIban` and the web adapter answers 400.

Files: `domain/Iban.kt` (new), `domain/Account.kt`, `application/OpenAccount.kt`,
`adapter/web/AccountController.kt`, `test/.../IbanTest.kt` (new).
