// expect: lint gocritic

// Package exitdefer is a cook go stack bad fixture.
package exitdefer

import (
	"fmt"
	"os"
)

// Run stops the program without its clean-up.
func Run() {
	defer fmt.Println("clean up")
	if len(os.Args) > 3 {
		os.Exit(1)
	}
}
