package com.acme.csv

import kotlin.test.Test
import kotlin.test.assertEquals

class CsvReaderTest {
    @Test
    fun quotedSeparatorStaysInTheField() {
        assertEquals(listOf(listOf("a,b", "c")), CsvReader().read("\"a,b\",c"))
    }
}
