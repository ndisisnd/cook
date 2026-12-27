// expect: floor tls-accept-invalid
pub fn client() -> reqwest::Result<reqwest::Client> {
    reqwest::Client::builder()
        .danger_accept_invalid_certs(true)
        .timeout(LIMIT)
        .build()
}
