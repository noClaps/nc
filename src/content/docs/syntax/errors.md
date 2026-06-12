---
title: Errors
---

## Throwing

You can throw errors and crash the program using the `throw` keyword, displaying the string as the error message.

```nc
throw "Error";
```

If a function in your code throws, it must have a `!` in its return type, and must be called with the `try` keyword.

```nc
fn add_throws(int a, int b) -> int! {
	if a < b {
		true -> { throw "first argument cannot be less than second argument"; }
		_ -> { return a + b; }
	}
}
```

Throwing functions must be called with `try`:

```nc
int c = try add_throws(3, 5); // throws
int d = try add_throws(5, 2);

assert(d == 7);
```

Any function that calls another function marked with `try` must itself be declared as a throwing function.

```nc
fn calc(int a, int b, str op) -> int! { // marked as throwing
  if op {
    "+" -> { return try add_throws(a, b); }
    _ -> { throw "Invalid operation"; }
  }
}
```

If a function throws but does not return anything, it can be marked as throwing with `-> !`:

```nc
fn is_valid(str source, str check) -> ! { // marked as throwing without return value
  if source {
    check -> {}
    _ -> { throw "Not valid"; }
  }
}
```

## Returning `error`

Functions that throw will immediately exit out of the program if they error. If you want to handle errors differently, you must return them as values from the function, usually in a [tuple](../types/tuple), and catch them with the `catch` keyword:

```nc
fn add_error(int a, int b) -> (int, error) {
  if a < b {
    true -> { return 0, error("first argument cannot be less than second argument"); }
    _ -> { return a + b, none; }
  }
}

// the error goes into the `err` variable, but you can name this whatever you'd like
int c = add_error(3, 5) catch err {
  eprint("{err}");
}

// `c` is of type `int` here
```

Of course, you can also return just an `error` without a value:

```nc
fn add_error(int a, int b) -> error {
  if a < b {
    true -> { return error("first argument cannot be less than second argument"); }
    false -> {
      print("{a + b}");
      return none;
    }
  }
}

add_error(3, 4) catch err {
  eprint("{err}");
}
```

## Returning `none`

Alternatively, you can handle the error inside the function, and simply return `none`:

```nc
fn add_opt(int a, int b) -> int? {
  if a < b {
    true -> {
      print("first argument cannot be less than second argument");
      return none;
    }
    _ -> { return a + b; }
  }
}

int? c = add_opt(3, 5);
assert(c == none);

int? d = add_opt(5, 2);
assert(d == 7);
```

Handling the error inside the function and returning `none` is more correct if you're building an application and you don't want an error to crash the application. If you want the application to crash on error, throwing is the correct option. Finally, if you're building a library to be used by other people, you likely want to return errors as values so that the user of your library can handle the error how they wish.

However, the language does not enforce this on you, and you are free to handle errors however you wish.
