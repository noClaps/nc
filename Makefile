all: highlight

hugo-build:
	@hugo --gc --minify --cleanDestinationDir

.PHONY: treelight
treelight:
	@cd treelight && cargo build --release

highlight: treelight hugo-build
	@for file in $$(find public -name '*.html'); do \
		(./treelight/target/release/treelight "$$file" &); \
	done; \
	wait
