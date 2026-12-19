plugins { kotlin("jvm"); id("org.springframework.boot") }
dependencies {
    implementation(project(":domain"))
    implementation(project(":application"))
    implementation(project(":adapters:persistence"))
    implementation(project(":adapters:web"))
}
