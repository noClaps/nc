all: highlight

hugo-build:
	@hugo --gc --minify --cleanDestinationDir

.PHONY: treelight
treelight:
	@cd treelight && cargo build --release

highlight: treelight hugo-build
	@find public -name '*.html' | xargs -I{} perl scripts/codeblocks.pl {} ./treelight/target/release/treelight
