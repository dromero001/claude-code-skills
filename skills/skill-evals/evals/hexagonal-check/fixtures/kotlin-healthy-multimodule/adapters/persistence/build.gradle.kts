plugins { kotlin("jvm") }
dependencies {
    implementation(project(":application"))
    implementation(project(":domain"))
    implementation("org.springframework.boot:spring-boot-starter-jdbc")
    testImplementation("org.testcontainers:postgresql")
}
