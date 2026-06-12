---
title: Functions
---

## `print()` and `println()`

These functions output to `stdout`. The difference between `print()` and `println()` is that `println()` appends a newline at the end of the output.

```nc
fn print(...)
fn println(...)
```

## `eprint()` and `eprintln()`

These functions output to `stderr`. The difference between `eprint()` and `eprintln()` is that `eprintln()` appends a newline at the end of the output.

```nc
fn eprint(...)
fn eprintln(...)
```

## `exit()`

This function is used to exit the program with a given exit code. Although this function is used to exit the program early, a function that uses it does not need to be called with `try`, because this is an intentional exit and not meant to be caused by an error.

```nc
fn exit(int code) -> !
```
