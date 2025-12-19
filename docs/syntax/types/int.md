# Int and BigInt

## Int

The `int` type is a 64-bit signed integer type.

You can declare `int`s by simply writing a number without a decimal point, or converting from a different type by using the `int()` function:

```nc
int myNum = 1
int myNum = int(1)
```

## Uint

The `uint` type is a 64-bit unsigned integer. A `uint` can be declared similarly to an `int`, and the `uint()` function can be called to convert from a different type:

```nc
uint myNum = 1 // cannot be negative
uint myNum = 1u // can also use the `u` suffix
uint myNum = uint(1) // equivalent to the above expression
```

!!! warning
    If a value exceeds the range of `int` or `uint`, the program will panic and crash.

## BigInt

There is also an arbitrary-precision integer type called `bigint`, which will be incompatible with the other `int` types, and will be slower. You can convert between `bigint` and `int`, but operations must be between the same type, e.g. you cannot add a `bigint` and an `int`. Converting from `bigint` to `int` will cap the value at the 64-bit signed integer limits.

You can declare a `bigint` by calling the `bigint()` function to convert it from a different type, or by simply writing the number:

```nc
bigint myBigInt = 1
bigint myBigInt = 1n // can also use the `n` suffix
bigint myBigInt = bigint(1) // equivalent to the above expression
```

If any of the integer conversion functions are used on a decimal, then only the integer part will be returned. So, for example, `int(2.5)` will become `2`.

## Hexadecimal and Octal

Hexadecimal numbers need to be prefixed with `0x`, for example, `0xFF`. The part after the `0x` is case-insensitive.

Octal numbers need to be prefixed with `0o`, for example, `0o777`.
