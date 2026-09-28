all: build

build: treelight
	@hugo --gc --minify --cleanDestinationDir
	@for file in $$(find public -name '*.html'); do \
		(./treelight/target/release/treelight "$$file" &); \
	done; \
	wait

.PHONY: treelight
treelight:
	@cd treelight && cargo build --release

