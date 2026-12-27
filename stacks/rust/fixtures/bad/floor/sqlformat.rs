// expect: floor sql-string-building
pub async fn find(pool: &PgPool, name: &str) -> sqlx::Result<User> {
    let sql = format!("SELECT * FROM users WHERE name = '{name}'");
    sqlx::query_as(AssertSqlSafe(sql)).fetch_one(pool).await
}
