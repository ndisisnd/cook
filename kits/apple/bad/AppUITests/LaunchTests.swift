import XCTest

final class LaunchTests: XCTestCase {
    func testLaunch() {
        let app = XCUIApplication()
        app.launch()
        sleep(2)
        XCTAssertTrue(app.buttons["Add"].exists)
    }
}
