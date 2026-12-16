import Foundation

final class Cache: @unchecked Sendable {
    var items: [String] = []
    var lock = os_unfair_lock()
    var name: String!
}

func load(_ data: [String: Any], urls: [URL]) throws -> String {
    print("loading")
    let first = urls.first!
    let raw = try! Data(contentsOf: first)
    // swiftlint:disable:next force_cast
    let title = data["title"] as! String
    if urls.count == 0 { return "" }
    let match = urls.filter { $0.isFileURL }.first
    return title + String(raw.count) + (match?.path ?? "")
}
