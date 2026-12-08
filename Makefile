CASES := Part1 Part2_Case1 Part2_Case2 Part2_Case2_Enhanced
.PHONY: all clean test demo $(CASES)
all: $(CASES)
$(CASES):
	$(MAKE) -C $@
clean:
	@set -e; for case in $(CASES); do $(MAKE) -C $$case clean; done
test: all
	python3 tests/test_transfer.py
demo: all
	python3 tests/test_transfer.py --demo
