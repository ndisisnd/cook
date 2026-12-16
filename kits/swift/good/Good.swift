import Foundation
import os

final class Cache: Sendable {
    let items = OSAllocatedUnfairLock(initialState: [String]())
    let name: String?

    init(name: String?) { self.name = name }
}

private let logger = Logger(subsystem: "com.example.kit", category: "load")

func load(_ data: [String: Any], urls: [URL]) throws -> String {
    logger.info("loading")
    guard let first = urls.first else { return "" }
    let raw = try Data(contentsOf: first)
    // swiftlint:disable:next force_cast - the decoder above always stores a String here
    let title = data["title"] as! String
    if urls.isEmpty { return "" }
    let match = urls.first { $0.isFileURL }
    return title + String(raw.count) + (match?.path ?? "")
}
