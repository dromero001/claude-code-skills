package com.acme.bank.domain

import java.math.BigInteger

/** An IBAN that passed the ISO 13616 checks: only [parse] creates one. */
@JvmInline
value class Iban private constructor(val value: String) {
    override fun toString() = value

    companion object {
        private val SHAPE = Regex("^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$")

        fun parse(raw: String): Iban? {
            val compact = raw.replace(" ", "").uppercase()
            if (!SHAPE.matches(compact)) return null
            val rearranged = compact.drop(4) + compact.take(4)
            val digits = rearranged.map { if (it.isLetter()) (it - 'A' + 10).toString() else it.toString() }.joinToString("")
            return if (BigInteger(digits).mod(BigInteger.valueOf(97)) == BigInteger.ONE) Iban(compact) else null
        }
    }
}
