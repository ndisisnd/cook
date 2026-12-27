use jsonwebtoken::{TokenData, dangerous::insecure_decode};

pub fn read(token: &str) -> jsonwebtoken::errors::Result<TokenData<Claims>> {
    insecure_decode::<Claims>(token)
}
