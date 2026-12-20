// expect: uses + hits

// Package gormsqlstringbuilding is a cook go stack candidate fixture.
package gormsqlstringbuilding

import "gorm.io/gorm"

// ByName finds users by name.
func ByName(db *gorm.DB, name string) *gorm.DB {
	return db.Where("name = '" + name + "'")
}
