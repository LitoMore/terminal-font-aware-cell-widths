bundle := build/libvterm-demo.app
app := $(bundle)/Contents
bin := $(app)/MacOS/libvterm-demo
vterm := Vendor/libvterm
files := $(wildcard $(vterm)/src/*.c) $(filter-out Sources/main.m,$(wildcard Sources/*.m))
headers := $(wildcard $(vterm)/include/*.h $(vterm)/src/*.h Sources/*.h)
flags := -Wall -O2 -fobjc-arc -mmacosx-version-min=14.0 -ISources -I$(vterm)/include \
         -framework Cocoa -framework CoreText -framework UniformTypeIdentifiers

.PHONY: all run test clean
all: $(bin)

$(bin): $(files) $(headers) Sources/main.m $(wildcard Resources/*) LICENSE $(vterm)/LICENSE Makefile
	mkdir -p $(app)/MacOS $(app)/Resources
	cp Resources/Info.plist $(app)
	cp Resources/*.otf Resources/*.md $(app)/Resources
	cp LICENSE $(app)/Resources/
	cp $(vterm)/LICENSE $(app)/Resources/libvterm-LICENSE
	clang $(flags) $(files) Sources/main.m -o $@
	codesign --force --sign - $(bundle)

run: all
	$(bin)

build/tests: $(files) $(headers) Tests/main.m
	mkdir -p build
	clang $(flags) $(files) Tests/main.m -o $@

test: build/tests
	build/tests

clean:
	rm -rf build

.PHONY: kitty-build kitty-demo kitty-test kitty-patch query-patch query-test
kitty-build:
	cd kitty && ./dev.sh build

kitty-demo:
	./demo.command

kitty-test: kitty-build
	cd kitty && ./test.py auto_glyph_width glyph_vertical_alignment glyph_width_query
	kitty/kitty/launcher/kitty +launch demo/check.py

query-test:
	python3 Tests/test_glyph_width.py
	cd kitty && ./test.py glyph_width_query
	python3 Tests/query_window.py

query-patch:
	python3 scripts/export_query.py

kitty-patch:
	mkdir -p build
	git -C kitty diff --binary HEAD > build/terminal-font-aware-cell-widths.patch
	cp kitty/LICENSE build/kitty-LICENSE

.PHONY: package
package:
	npm --prefix web run build
	npm --prefix web test
	npm --prefix web run offline
	uv run --locked python scripts/package.py
