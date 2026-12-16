final class Counter {
    var value = 0
}

func bump(_ counter: Counter) {
    Task.detached { counter.value += 1 }
    counter.value += 1
}
