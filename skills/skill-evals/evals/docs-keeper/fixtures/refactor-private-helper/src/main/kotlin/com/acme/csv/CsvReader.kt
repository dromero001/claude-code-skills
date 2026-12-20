package com.acme.csv

/** Reads CSV text into rows. Quoted fields may contain the separator. */
class CsvReader(private val separator: Char = ',') {

    fun read(text: String): List<List<String>> =
        text.lineSequence().filter { it.isNotBlank() }.map { splitFields(it) }.toList()

    private fun splitFields(line: String): List<String> {
        val fields = mutableListOf<String>()
        val current = StringBuilder()
        var quoted = false
        for (ch in line) {
            when {
                ch == '"' -> quoted = !quoted
                ch == separator && !quoted -> fields.add(current.take())
                else -> current.append(ch)
            }
        }
        fields.add(current.take())
        return fields
    }

    private fun StringBuilder.take(): String = toString().also { clear() }
}
