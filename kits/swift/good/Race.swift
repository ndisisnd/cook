actor Counter {
    var value = 0

    func increment() { value += 1 }
}

func bump(_ counter: Counter) {
    Task.detached { await counter.increment() }
    Task { await counter.increment() }
}
