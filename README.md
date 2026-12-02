# NC Design

This repository holds the design specification for the NC programming language.

## Build instructions

You'll need [Python 3](https://www.python.org), [blackrock](https://github.com/noClaps/blackrock) (for converting Markdown to HTML fragments), and [Rust](https://rust-lang.org) (for `treelight` syntax highlighting).

Clone the repo:

```sh
git clone https://arbor.klado.dev/nclang/design.git
cd design
```

Build the site:

```sh
make
```

This will build the site and place the output files in `public/`.

To preview the site locally on `http://localhost:8000`:

```sh
make serve
```
