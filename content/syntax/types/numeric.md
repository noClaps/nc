---
title: Numeric
---

There are 3 numeric types in NC: `int`, `uint`, and `float`.

## Integer

> [!CAUTION]
> If a value exceeds the range of `int` or `uint`, the program will panic and crash.

### Int

The `int` type is a 64-bit signed integer type.

You can declare `int`s by simply writing a number without a decimal point.

```nc
int my_num = 1
```

### Uint

The `uint` type is a 64-bit unsigned integer. A `uint` can be declared similarly to an `int`:

```nc
uint my_num = 1 // cannot be negative
uint my_num = 1u // can also use the `u` suffix
```

### Binary, Hexadecimal and Octal

Binary numbers need to be prefixed with `0b`, for example, `0b1011`.

Hexadecimal numbers need to be prefixed with `0x`, for example, `0xFF`. The part after the `0x` is case-insensitive.

Octal numbers need to be prefixed with `0o`, for example, `0o777`.

## Float

The `float` type is a 64-bit floating point number, following the [IEEE 754](https://en.wikipedia.org/wiki/IEEE_754) standard. It can be declared by writing a number with a decimal point.

```nc
float my_float = 1.0
```
