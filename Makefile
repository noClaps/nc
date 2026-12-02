.PHONY: all build serve treelight clean

all: build

build: treelight
	@python3 build.py
	@./treelight/target/release/treelight $$(find public -name '*.html')

serve: build
	@serve public

treelight:
	@cd treelight && cargo build --release

clean:
	@rm -rf public
