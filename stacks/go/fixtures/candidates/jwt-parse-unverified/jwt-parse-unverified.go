// expect: uses + hits

// Package jwtparseunverified is a cook go stack candidate fixture.
package jwtparseunverified

import jwt "github.com/golang-jwt/jwt/v5"

// Subject reads the subject without checking the signature.
func Subject(tok string) (string, error) {
	claims := jwt.MapClaims{}
	if _, _, err := jwt.NewParser().ParseUnverified(tok, claims); err != nil {
		return "", err
	}
	s, _ := claims["sub"].(string)
	return s, nil
}
