<!-- Hand-maintained routing index. Keep in sync with SKILL.md frontmatter. -->
# ios Skills Index

## File Match (auto-check against the file you are editing)

| Skill | File pattern | Keywords |
| ----- | ------------ | -------- |
| **ios** | `**/Info.plist`, `**/*.entitlements`, `**/PrivacyInfo.xcprivacy` | iPadOS, iPhone, iPad, UIKit, UIApplication, UIScene, SceneDelegate, scenePhase, presentationDetents, size class, universal link, BGTaskScheduler, APNs, Live Activity, WidgetKit, App Tracking Transparency, Sign in with Apple, TestFlight, provisioning profile, XCUITest |
| ios → navigation-and-ui ref | `**/*App.swift`, `**/SceneDelegate.swift`, `**/AppDelegate.swift` | UIScene, UISceneDelegate, scenePhase, NavigationStack, presentationDetents, size class, horizontalSizeClass, iPhone Duo, UIRequiresFullScreen, universal link, apple-app-site-association, ReservedRegion |
| ios → background-and-notifications ref | `**/*Widget*.swift`, `**/NotificationService.swift` | BGTaskScheduler, BGAppRefreshTask, BGProcessingTask, BGContinuedProcessingTask, APNs, UNUserNotificationCenter, Notification Service Extension, Live Activity, ActivityKit, WidgetKit, AppIntent |
| ios → privacy-and-accounts ref | — | App Tracking Transparency, ATTrackingManager, IDFA, Sign in with Apple, ASWebAuthenticationSession |
| ios → distribution ref | `**/ExportOptions.plist`, `**/fastlane/**` | TestFlight, App Store Connect, provisioning profile, mobileprovision, ITMS-90870, UILaunchScreen |
| ios → testing ref | `**/*UITests/**`, `**/*.xctestplan` | XCUITest, XCUIApplication |

> Load `<SKILLS>/ios/SKILL.md` for iOS/iPadOS app targets. Shared Apple rules load from `<SKILLS>/apple/SKILL.md` (the `ios` vocab tag routes there too); Swift language rules live in `<SKILLS>/swift/`.
> Load `<SKILLS>/ios/refs/navigation-and-ui.md`, `background-and-notifications.md`, `privacy-and-accounts.md`, `distribution.md` or `testing.md` when the row above matches.
