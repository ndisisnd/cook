---
last_reviewed: 2026-12-27
---
# Jetpack Compose

Read this for `@Composable` code.

## Critical — Composition

- **Do nothing but describe the interface in a composable's body.** It can run many times, in any order, and be thrown away. Put network calls, navigation, logging and changes to outside state in an event handler or an effect.
- **Never write to state in a composable's body.** A value that the body also reads and that changes each time recomposes forever. Write state from an event handler such as `onClick`, or from an effect.
- **Give an effect the right keys.** `LaunchedEffect(id)` restarts when `id` changes. `LaunchedEffect(Unit)` runs each time the composable enters the screen, also after rotation, so do not use it for work that must happen only once. It keeps the old values, so read a callback that may change through `rememberUpdatedState`.
- **Undo what an effect registers.** Use `DisposableEffect` with `onDispose` for listeners and observers.
- **Start work from a click with `rememberCoroutineScope` or the ViewModel, never with `LaunchedEffect` and a flag.**

## Critical — State

- **Use `remember` for values that must last between recompositions, and `rememberSaveable` when they must survive rotation and the end of the process.**
- **Move state up to the lowest parent that needs it.** Pass the value down and events up. A reusable composable takes values and callbacks, never a ViewModel.
- **Never put a `MutableList` or other mutable object in state and then change it.** Compose does not notice. Use an immutable copy or `mutableStateListOf`.

## Major — Lists and speed

- **Give each item in a lazy list a stable, unique `key`, and a `contentType` when the rows differ.** Without a key, state moves to the wrong row when items are added or moved. The key must be a type that a `Bundle` can store, never the list index or `hashCode()`.
- **Read values that change often as late as possible.** Use `Modifier.offset { }` and `Modifier.graphicsLayer { }` with a lambda for scrolling and animation, and `remember { derivedStateOf { } }` when many changes lead to few results.
- **Measure in a release build before you optimise.** Debug builds of Compose are slow. Do not add `ImmutableList` or `@Stable` everywhere without a measurement.

## Major — Reusable composables

- **Take a `modifier: Modifier = Modifier` as the first optional parameter, and apply it once, to the outermost element.**
- **Read colours, type and shapes from `MaterialTheme`, and check the dark theme.**
- **Handle system bars and the keyboard with `Scaffold` padding or inset modifiers.** Apply the padding that `Scaffold` gives you.

## Major — Tests

- **Find elements by their text or description, not by position.** Use `testTag` only when there is nothing else, and use the v2 test rules in new tests.
- **Test a screen by passing it a state object**, without its ViewModel.
