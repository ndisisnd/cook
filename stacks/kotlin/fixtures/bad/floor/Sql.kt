// expect: floor sql-string-building
package app

import java.sql.Connection

fun find(
    db: Connection,
    name: String,
) = db.prepareStatement("SELECT id FROM orders WHERE customer = '$name'")
