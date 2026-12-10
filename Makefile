CC ?= cc
CFLAGS ?= -Wall -Wextra -Wpedantic -Wshadow -std=c99 -O2
CPPFLAGS ?=
LDFLAGS ?=
LDLIBS ?=
PYTHON ?= python3
DOCKER ?= docker
DOCKER_IMAGE ?= cshell-test:local
RUNTIME_IMAGE ?= cshell:local
PIPELINE_IMAGE ?= cshell-pipeline-test:local
TEST_BINARY ?= ./cshell
TEST_SUITE ?= build/tests/runtime.json
# Clear TEST_TARGET when testing an already available executable, e.g. /bin/sh.
TEST_TARGET ?= cshell
TEST_TIMEOUT ?= 5
TEST_OUTPUT_LIMIT ?= 65536
TEST_CASE ?=
PTY_TEST_BINARY ?= ./cshell
PTY_TEST_SUITE ?= build/tests/runtime-pty.json
PTY_TEST_TARGET ?= cshell
PTY_TEST_CASE ?=

# Reuse the configured, pinned gnulib regex library shipped with M4.
HOST_GNULIB_DIR = build/host-m4-source/m4-1.4.20/lib
HOST_GNULIB_CPPFLAGS = -I$(HOST_GNULIB_DIR) -include $(HOST_GNULIB_DIR)/config.h
HOST_GNULIB_LIB = $(HOST_GNULIB_DIR)/libm4.a

HOST_FORMAT_SOURCES = tools/host-profile/format.c tools/host-profile/format.h
HOST_FORMAT_PLAIN_DIR = build/host-format-plain/build/host-m4-source/m4-1.4.20/lib
HOST_FORMAT_SAN_DIR = build/host-format-sanitizer/build/host-m4-source/m4-1.4.20/lib
HOST_SAN_FLAGS = -std=c99 -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer
# Resource probes always use an uninstrumented formatter, including when the
# main profile uses ASan; startup mappings change their measured limits.
ifneq ($(findstring -fsanitize,$(CFLAGS) $(LDFLAGS)),)
HOST_RESOURCE_FORMAT_OBJECT = build/host-format-plain.o
HOST_RESOURCE_FORMAT_LIB = $(HOST_FORMAT_PLAIN_DIR)/libm4.a
else
HOST_RESOURCE_FORMAT_OBJECT = build/host-format.o
HOST_RESOURCE_FORMAT_LIB = $(HOST_GNULIB_LIB)
endif

CSHELL_CPPFLAGS = -pthread -D_POSIX_C_SOURCE=200809L -Iinclude
OBJECTS = build/main.o $(EXECUTE_OBJECTS) build/invocation.o
INPUT_OBJECTS = build/input.o build/invocation.o
INPUT_HEADERS = include/cshell/input.h include/cshell/invocation.h include/cshell/options.h
INPUT_FAULT_OBJECTS = build/tests/fault-input.o build/tests/fault-invocation.o
LEXER_HEADERS = include/cshell/stack.h include/cshell/character.h include/cshell/lexer.h include/cshell/input.h include/cshell/arithmetic.h
LEXER_SUPPORT_OBJECTS = build/arithmetic.o build/state.o build/alias.o
ALIAS_HEADERS = include/cshell/alias.h include/cshell/input.h
PARSER_HEADERS = $(ALIAS_HEADERS) include/cshell/parser.h include/cshell/ast.h include/cshell/quote.h $(LEXER_HEADERS)
PARSER_OBJECTS = build/parser.o build/ast.o build/lexer.o build/input.o build/quote.o
PARSER_FAULT_OBJECTS = build/tests/parser-fault-alias.o build/tests/parser-fault-parser.o build/tests/parser-fault-ast.o \
	build/tests/parser-fault-lexer.o build/tests/parser-fault-input.o build/tests/parser-fault-quote.o
STATE_HEADERS = include/cshell/state.h $(INPUT_HEADERS)
EXPAND_HEADERS = include/cshell/expand.h include/cshell/arithmetic.h include/cshell/quote.h $(LEXER_HEADERS) $(STATE_HEADERS)
EXPAND_OBJECTS = build/expand.o build/quote.o build/arithmetic.o
EXECUTE_HEADERS = src/prepare.h include/cshell/output.h $(EXPAND_HEADERS) include/cshell/jobs.h include/cshell/traps.h include/cshell/builtin.h include/cshell/execute.h include/cshell/redirect.h $(PARSER_HEADERS) $(STATE_HEADERS)
EXECUTE_OBJECTS = build/jobs.o build/traps.o build/builtin.o build/utility.o build/execute.o build/prepare.o build/redirect.o $(PARSER_OBJECTS) build/state.o build/alias.o build/expand.o build/arithmetic.o $(FIELDS_OBJECTS)
EXECUTE_FAULT_OBJECTS = build/tests/execute-fault-utility.o build/tests/execute-fault-jobs.o build/tests/execute-fault-traps.o build/tests/execute-fault-prepare.o build/tests/execute-fault-expand.o build/tests/execute-fault-fields.o build/tests/execute-fault-pathname.o build/tests/execute-fault-arithmetic.o build/tests/execute-fault-execute.o build/tests/execute-fault-redirect.o build/tests/execute-fault-state.o
FIELDS_HEADERS = $(EXPAND_HEADERS) src/field_internal.h
FIELDS_OBJECTS = build/fields.o build/pathname.o
FIELDS_FAULT_OBJECTS = build/tests/fields-fault-fields.o build/tests/fields-fault-pathname.o

.PHONY: all test test-input test-lexer test-parser test-alias test-state test-expand test-fields test-execute test-pipeline test-context test-runtime test-runtime-pty test-portability test-redirection-offset test-pty test-traps test-harness docker-build docker-test docker-test-pty docker-shell clean

all: cshell

cshell: $(OBJECTS) build/character.o build/stack.o
	$(CC) -pthread $(CFLAGS) $(LDFLAGS) -o $@ $(OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/main.o: src/main.c $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

$(INPUT_OBJECTS): build/%.o: src/%.c $(INPUT_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/input_fixture: tests/input_fixture.c $(INPUT_OBJECTS) $(INPUT_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/input_fixture.c $(INPUT_OBJECTS) $(LDLIBS)

$(INPUT_FAULT_OBJECTS): build/tests/fault-%.o: src/%.c $(INPUT_HEADERS) tests/input_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/input_faults.h -c $< -o $@

build/tests/input_faults: tests/input_faults.c tests/input_faults.h $(INPUT_FAULT_OBJECTS) $(INPUT_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/input_faults.c $(INPUT_FAULT_OBJECTS) $(LDLIBS)

test-input: build/tests/input_fixture build/tests/input_faults
	$(PYTHON) tests/input.py build/tests/input_fixture --fault-binary build/tests/input_faults

build/lexer.o: src/lexer.c $(LEXER_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/lexer_fixture: tests/lexer_fixture.c build/lexer.o $(LEXER_HEADERS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/lexer_fixture.c build/lexer.o $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/fault-lexer.o: src/lexer.c $(LEXER_HEADERS) tests/lexer_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/lexer_faults.h -c $< -o $@

build/tests/lexer_faults: tests/lexer_faults.c tests/lexer_faults.h build/tests/fault-lexer.o $(LEXER_HEADERS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/lexer_faults.c build/tests/fault-lexer.o $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o $(LDLIBS)

test-lexer: build/tests/lexer_fixture build/tests/lexer_faults
	$(PYTHON) tests/lexer.py build/tests/lexer_fixture --fault-binary build/tests/lexer_faults

build/parser.o build/ast.o: build/%.o: src/%.c $(PARSER_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/quote.o: src/quote.c include/cshell/quote.h include/cshell/character.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/parser_fixture: tests/parser_fixture.c $(PARSER_OBJECTS) $(PARSER_HEADERS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/parser_fixture.c $(PARSER_OBJECTS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/ast_fixture: tests/ast_fixture.c build/ast.o build/lexer.o $(PARSER_HEADERS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/ast_fixture.c build/ast.o build/lexer.o $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o $(LDLIBS)

$(PARSER_FAULT_OBJECTS): build/tests/parser-fault-%.o: src/%.c $(PARSER_HEADERS) tests/parser_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/parser_faults.h -c $< -o $@

build/tests/parser_faults: tests/parser_faults.c tests/parser_faults.h $(PARSER_FAULT_OBJECTS) $(PARSER_HEADERS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/parser_faults.c $(PARSER_FAULT_OBJECTS) $(filter-out build/alias.o,$(LEXER_SUPPORT_OBJECTS)) build/character.o build/stack.o $(LDLIBS)

test-parser: build/tests/parser_fixture build/tests/parser_faults build/tests/ast_fixture
	$(PYTHON) tests/parser.py build/tests/parser_fixture --fault-binary build/tests/parser_faults
	./build/tests/ast_fixture

build/alias.o: src/alias.c $(ALIAS_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/alias_storage: tests/alias_storage.c build/alias.o $(ALIAS_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/alias_storage.c build/alias.o $(LDLIBS)

build/tests/alias_lexer: tests/alias_lexer.c build/lexer.o $(LEXER_HEADERS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/alias_lexer.c build/lexer.o $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/alias_parser: tests/alias_parser.c $(PARSER_OBJECTS) $(PARSER_HEADERS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/alias_parser.c $(PARSER_OBJECTS) $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/fault-alias.o: src/alias.c $(ALIAS_HEADERS) tests/alias_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/alias_faults.h -c $< -o $@

build/tests/alias_faults: tests/alias_faults.c tests/alias_faults.h build/tests/fault-alias.o $(ALIAS_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/alias_faults.c build/tests/fault-alias.o $(LDLIBS)

test-alias: build/tests/alias_storage build/tests/alias_lexer build/tests/alias_parser build/tests/alias_faults
	$(PYTHON) tests/smoke.py ./build/tests/alias_storage --suite tests/fixtures/alias.json
	$(PYTHON) tests/smoke.py ./build/tests/alias_lexer --suite tests/fixtures/alias.json
	$(PYTHON) tests/smoke.py ./build/tests/alias_parser --suite tests/fixtures/alias.json
	$(PYTHON) tests/smoke.py ./build/tests/alias_faults --suite tests/fixtures/alias.json

build/state.o: src/state.c $(STATE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/state_fixture: tests/state_fixture.c build/state.o build/alias.o $(INPUT_OBJECTS) $(STATE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/state_fixture.c build/state.o build/alias.o $(INPUT_OBJECTS) $(LDLIBS)

build/tests/fault-state.o: src/state.c $(STATE_HEADERS) tests/state_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/state_faults.h -c $< -o $@

build/tests/state_faults: tests/state_faults.c tests/state_faults.h build/tests/fault-state.o build/alias.o $(STATE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/state_faults.c build/tests/fault-state.o build/alias.o $(LDLIBS)

test-state: build/tests/state_fixture build/tests/state_faults
	$(PYTHON) tests/smoke.py ./build/tests/state_fixture --suite tests/fixtures/state.json
	$(PYTHON) tests/smoke.py ./build/tests/state_faults --suite tests/fixtures/state-faults.json

build/expand.o build/arithmetic.o: build/%.o: src/%.c $(EXPAND_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/expand_fixture: tests/expand_fixture.c $(EXPAND_OBJECTS) $(FIELDS_OBJECTS) build/state.o build/alias.o build/lexer.o $(EXPAND_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/expand_fixture.c $(EXPAND_OBJECTS) $(FIELDS_OBJECTS) build/state.o build/alias.o build/lexer.o build/character.o build/stack.o $(LDLIBS)

build/tests/fault-expand.o build/tests/fault-quote.o build/tests/fault-fields.o build/tests/fault-pathname.o: build/tests/fault-%.o: src/%.c $(EXPAND_HEADERS) tests/expand_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/expand_faults.h -c $< -o $@

build/tests/expand_faults: tests/expand_faults.c tests/expand_faults.h build/tests/fault-expand.o build/tests/fault-quote.o build/arithmetic.o build/tests/fault-fields.o build/tests/fault-pathname.o build/state.o build/alias.o build/lexer.o $(EXPAND_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/expand_faults.c build/tests/fault-expand.o build/tests/fault-quote.o build/arithmetic.o build/tests/fault-fields.o build/tests/fault-pathname.o build/state.o build/alias.o build/lexer.o build/character.o build/stack.o $(LDLIBS)

build/tests/arithmetic_fixture: tests/arithmetic_fixture.c build/arithmetic.o build/state.o build/alias.o $(EXPAND_HEADERS) build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/arithmetic_fixture.c build/arithmetic.o build/state.o build/alias.o build/stack.o $(LDLIBS)

build/tests/quote_fixture: tests/quote_fixture.c build/quote.o include/cshell/quote.h build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/quote_fixture.c build/quote.o build/character.o build/stack.o $(LDLIBS)

build/tests/arith-fault-arithmetic.o build/tests/arith-fault-state.o: build/tests/arith-fault-%.o: src/%.c $(EXPAND_HEADERS) tests/arithmetic_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/arithmetic_faults.h -c $< -o $@

build/tests/arithmetic_faults: tests/arithmetic_faults.c tests/arithmetic_faults.h build/tests/arith-fault-arithmetic.o build/tests/arith-fault-state.o build/alias.o $(EXPAND_HEADERS) build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/arithmetic_faults.c build/tests/arith-fault-arithmetic.o build/tests/arith-fault-state.o build/alias.o build/stack.o $(LDLIBS)

$(FIELDS_OBJECTS): build/%.o: src/%.c $(FIELDS_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/fields_fixture: tests/fields_fixture.c $(FIELDS_OBJECTS) $(EXPAND_OBJECTS) build/state.o build/alias.o build/lexer.o $(FIELDS_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/fields_fixture.c $(FIELDS_OBJECTS) $(EXPAND_OBJECTS) build/state.o build/alias.o build/lexer.o build/character.o build/stack.o $(LDLIBS)

$(FIELDS_FAULT_OBJECTS): build/tests/fields-fault-%.o: src/%.c $(FIELDS_HEADERS) tests/fields_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/fields_faults.h -c $< -o $@

build/tests/fields_faults: tests/fields_faults.c tests/fields_faults.h $(FIELDS_FAULT_OBJECTS) build/state.o build/alias.o $(FIELDS_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/fields_faults.c $(FIELDS_FAULT_OBJECTS) build/state.o build/alias.o build/character.o build/stack.o $(LDLIBS)

test-fields: build/tests/fields_fixture build/tests/fields_faults
	$(PYTHON) tests/fields.py build/tests/fields_fixture --fault-binary build/tests/fields_faults

test-expand: test-fields build/tests/arithmetic_faults build/tests/expand_fixture build/tests/expand_faults build/tests/arithmetic_fixture build/tests/quote_fixture
	$(PYTHON) tests/smoke.py ./build/tests/expand_fixture --suite tests/fixtures/expand.json
	$(PYTHON) tests/smoke.py ./build/tests/expand_faults --suite tests/fixtures/expand-faults.json
	$(PYTHON) tests/smoke.py ./build/tests/arithmetic_fixture --suite tests/fixtures/arithmetic.json
	$(PYTHON) tests/smoke.py ./build/tests/quote_fixture --suite tests/fixtures/quote.json
	$(PYTHON) tests/smoke.py ./build/tests/arithmetic_faults --suite tests/fixtures/arithmetic-faults.json

build/execute.o build/prepare.o build/redirect.o build/builtin.o build/utility.o: build/%.o: src/%.c $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/execute_fixture: tests/execute_fixture.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/execute_fixture.c $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/execute_helper: tests/execute_helper.c
	mkdir -p $(dir $@)
	# The helper observes descriptors after exec; sanitizer startup can reopen
	# intentionally closed standard descriptors before main on macOS.
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(filter-out -fsanitize=%,$(CFLAGS)) \
		$(filter-out -fsanitize=%,$(LDFLAGS)) -o $@ $< $(LDLIBS)

$(EXECUTE_FAULT_OBJECTS): build/tests/execute-fault-%.o: src/%.c $(EXECUTE_HEADERS) tests/execute_faults.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/execute_faults.h -c $< -o $@

build/tests/execute_faults: tests/execute_faults.c tests/execute_faults.h tests/crash_notification.h $(EXECUTE_FAULT_OBJECTS) $(PARSER_OBJECTS) build/alias.o build/builtin.o $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/execute_faults.c $(EXECUTE_FAULT_OBJECTS) $(PARSER_OBJECTS) build/alias.o build/builtin.o build/character.o build/stack.o $(LDLIBS)

build/tests/assignment_fixture: tests/assignment_fixture.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/assignment_fixture.c $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/runtime.json build/tests/runtime-pty.json build/tests/traps.json build/tests/control-flow.json build/tests/evaluation.json build/tests/options.json build/tests/syntax.json build/tests/execution.json build/tests/state-builtins.json build/tests/expansion.json: tests/parser_recovery_cases.py tests/expansion_cases.py tests/state_builtin_cases.py tests/runtime_cases.py tests/execution_redirection_cases.py tests/execution_cases.py tests/syntax_cases.py tests/trap_cases.py tests/option_cases.py tests/option_evidence_cases.py tests/substitution_cases.py tests/control_flow_cases.py tests/evaluation_cases.py build/tests/execute_helper
	$(PYTHON) tests/runtime_cases.py --helper build/tests/execute_helper --output $@

.PHONY: test-control
test-control: cshell build/tests/control-flow.json build/tests/execute_faults
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/control-flow.json \
		--timeout "$(TEST_TIMEOUT)" --output-limit "$(TEST_OUTPUT_LIMIT)"
	$(PYTHON) tests/control_flow.py build/tests/execute_faults

test-runtime: cshell build/tests/runtime.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/runtime.json \
		--timeout "$(TEST_TIMEOUT)" --output-limit "$(TEST_OUTPUT_LIMIT)"

.PHONY: test-syntax test-invocation
test-invocation: cshell
	$(PYTHON) tests/invocation.py ./cshell

test-syntax: cshell build/tests/syntax.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/syntax.json
	$(PYTHON) tests/invocation.py ./cshell

build/tests/redirection_offset_helper: tests/redirection_offset_helper.c
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

test-redirection-offset: cshell build/tests/redirection_offset_helper
	$(PYTHON) tests/redirection_offsets.py ./cshell build/tests/redirection_offset_helper

test-portability: cshell build/tests/character_fixture test-locale-pathname
	$(PYTHON) tests/portability.py ./cshell

test-runtime-pty: cshell build/tests/runtime-pty.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/runtime-pty.json \
		--timeout "$(TEST_TIMEOUT)" --output-limit "$(TEST_OUTPUT_LIMIT)"

build/tests/pipeline_fixture: tests/pipeline_fixture.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/pipeline_fixture.c $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

test-pipeline: build/tests/execute_fixture build/tests/execute_helper build/tests/pipeline_fixture build/tests/execute_faults
	$(PYTHON) tests/pipeline.py build/tests/execute_fixture --helper build/tests/execute_helper --api-binary build/tests/pipeline_fixture --fault-binary build/tests/execute_faults

build/tests/context_fixture: tests/context_fixture.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/context-schedule-execute.o: src/execute.c $(EXECUTE_HEADERS) tests/context_schedule.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/context_schedule.h -c $< -o $@

build/tests/context_schedule: tests/context_fixture.c build/tests/context-schedule-execute.o $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -DCSH_CONTEXT_SCHEDULE -o $@ $< build/tests/context-schedule-execute.o $(filter-out build/execute.o,$(EXECUTE_OBJECTS)) build/character.o build/stack.o $(LDLIBS)

test-context: cshell build/tests/context_fixture build/tests/context_schedule build/tests/execute_helper build/tests/execute_faults
	$(PYTHON) tests/contexts.py ./cshell --helper build/tests/execute_helper --api-binary build/tests/context_fixture --schedule-binary build/tests/context_schedule --fault-binary build/tests/execute_faults

test-execute: build/tests/execute_fixture build/tests/execute_helper build/tests/execute_faults build/tests/assignment_fixture
	$(PYTHON) tests/execute.py build/tests/execute_fixture --helper build/tests/execute_helper --fault-binary build/tests/execute_faults --assignment-binary build/tests/assignment_fixture

build/tests/builtin_fixture: tests/builtin_fixture.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

.PHONY: test-builtins
test-builtins: build/tests/builtin_fixture build/tests/execute_fixture
	./build/tests/builtin_fixture
	$(PYTHON) tests/builtins.py build/tests/execute_fixture

test: test-host-inventory test-execution-contracts test-host-utilities test-state-observations test-invocation test-control test-jobs test-traps test-substitution test-builtins test-portability test-redirection-offset test-prompt $(TEST_TARGET) test-input test-lexer test-parser test-alias test-state test-expand test-execute test-pipeline test-context $(TEST_SUITE)
	$(PYTHON) tests/smoke.py "$(TEST_BINARY)" --suite "$(TEST_SUITE)" \
		--timeout "$(TEST_TIMEOUT)" --output-limit "$(TEST_OUTPUT_LIMIT)" $(if $(strip $(TEST_CASE)),--case "$(TEST_CASE)")

test-pty: test-jobs-pty $(PTY_TEST_TARGET) $(PTY_TEST_SUITE)
	$(PYTHON) tests/smoke.py "$(PTY_TEST_BINARY)" --suite "$(PTY_TEST_SUITE)" \
		--timeout "$(TEST_TIMEOUT)" --output-limit "$(TEST_OUTPUT_LIMIT)" $(if $(strip $(PTY_TEST_CASE)),--case "$(PTY_TEST_CASE)")

test-harness:
	$(PYTHON) -m unittest discover -s tests -p 'test_*harness.py' -v

docker-build:
	$(DOCKER) build --target development --tag "$(DOCKER_IMAGE)" --build-arg "TEST_TARGET=$(TEST_TARGET)" .

docker-test: docker-build
	$(DOCKER) run --rm --init "$(DOCKER_IMAGE)" make test \
		"TEST_BINARY=$(TEST_BINARY)" "TEST_SUITE=$(TEST_SUITE)" \
		"TEST_TARGET=$(TEST_TARGET)" "TEST_TIMEOUT=$(TEST_TIMEOUT)" \
		"TEST_OUTPUT_LIMIT=$(TEST_OUTPUT_LIMIT)" "TEST_CASE=$(TEST_CASE)"

docker-test-pty:
	$(MAKE) docker-build "TEST_TARGET=$(PTY_TEST_TARGET)"
	$(DOCKER) run --rm --init "$(DOCKER_IMAGE)" make test-pty \
		"PTY_TEST_BINARY=$(PTY_TEST_BINARY)" "PTY_TEST_SUITE=$(PTY_TEST_SUITE)" \
		"PTY_TEST_TARGET=$(PTY_TEST_TARGET)" "TEST_TIMEOUT=$(TEST_TIMEOUT)" \
		"TEST_OUTPUT_LIMIT=$(TEST_OUTPUT_LIMIT)" "PTY_TEST_CASE=$(PTY_TEST_CASE)"

docker-shell: docker-build
	$(DOCKER) run --rm --init -it "$(DOCKER_IMAGE)" /bin/sh

clean:
	rm -rf build cshell

build/jobs.o: src/jobs.c $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/traps.o: src/traps.c $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/jobs_helper: tests/jobs_helper.c
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(filter-out -fsanitize=%,$(CFLAGS)) $(filter-out -fsanitize=%,$(LDFLAGS)) -o $@ $< $(LDLIBS)

build/tests/jobs-pty.json: tests/jobs_cases.py build/tests/jobs_helper
	$(PYTHON) tests/jobs_cases.py --helper build/tests/jobs_helper --shell ./cshell --output $@

.PHONY: test-jobs-pty
test-jobs-pty: cshell build/tests/jobs-pty.json build/tests/execute_faults
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/jobs-pty.json --timeout 10
	$(PYTHON) tests/smoke.py ./build/tests/execute_faults --suite tests/fixtures/jobs-fault-pty.json

build/tests/jobs_fixture: tests/jobs_fixture.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/prompt-fault-main.o: src/main.c tests/prompt_faults.h $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/prompt_faults.h -c $< -o $@

build/tests/prompt_faults: tests/prompt_faults.c tests/prompt_faults.h build/tests/prompt-fault-main.o $(EXECUTE_OBJECTS) build/invocation.o build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/prompt_faults.c build/tests/prompt-fault-main.o $(EXECUTE_OBJECTS) build/invocation.o build/character.o build/stack.o $(LDLIBS)

.PHONY: test-prompt
test-prompt: build/tests/prompt_faults
	$(PYTHON) tests/smoke.py ./build/tests/prompt_faults --suite tests/fixtures/prompt-faults.json

.PHONY: test-jobs
test-jobs: cshell build/tests/jobs_fixture build/tests/execute_faults
	$(PYTHON) tests/jobs.py ./cshell --api-binary build/tests/jobs_fixture --fault-binary build/tests/execute_faults

build/tests/wait-jobs.o: src/jobs.c $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -Dsigsuspend=csh_wait_sigsuspend -c $< -o $@

build/tests/wait_handshake: tests/wait_handshake.c build/main.o build/invocation.o build/tests/wait-jobs.o $(EXECUTE_OBJECTS) build/character.o build/stack.o
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< build/main.o build/invocation.o build/tests/wait-jobs.o $(filter-out build/jobs.o,$(EXECUTE_OBJECTS)) build/character.o build/stack.o $(LDLIBS)

build/tests/signal_edges_helper: tests/signal_edges_helper.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

build/tests/permission-jobs.o: src/jobs.c $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -Dkill=csh_permission_kill -c $< -o $@

build/tests/kill_permission: tests/kill_permission.c build/tests/permission-jobs.o $(EXECUTE_OBJECTS) build/character.o build/stack.o
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< build/tests/permission-jobs.o $(filter-out build/jobs.o,$(EXECUTE_OBJECTS)) build/character.o build/stack.o $(LDLIBS)

.PHONY: test-signal-edges
test-signal-edges: cshell build/tests/signal_edges_helper build/tests/kill_permission
	$(PYTHON) tests/signal_edges.py ./cshell build/tests/signal_edges_helper build/tests/kill_permission

test-traps: test-trap-runtime test-signal-edges cshell build/tests/execute_helper build/tests/wait_handshake
	$(PYTHON) tests/traps.py ./cshell
	$(PYTHON) tests/signal_contracts.py ./cshell build/tests/execute_helper
	$(PYTHON) tests/wait_handshake.py build/tests/wait_handshake

# CSH-050: retain the original trap/EXIT witnesses in focused validation.
.PHONY: test-trap-runtime test-jobs-signals
test-trap-runtime: cshell build/tests/traps.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/traps.json

# All jobs, trap, signal, and terminal witnesses, including lifecycle APIs.
# Use serial make for evidence runs to avoid concurrent PTY/snapshot load.
test-jobs-signals: test-jobs test-traps test-jobs-pty test-runtime-pty

build/tests/substitution_fixture: tests/substitution_fixture.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

.PHONY: test-substitution
test-substitution: build/tests/substitution_fixture build/tests/execute_faults
	$(PYTHON) tests/substitution.py build/tests/substitution_fixture build/tests/execute_faults

.PHONY: test-evaluation
test-evaluation: cshell build/tests/evaluation.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/evaluation.json

.PHONY: test-options
test-options: cshell build/tests/options.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/options.json

.PHONY: test-expansion
test-expansion: cshell build/tests/expansion.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/expansion.json

.PHONY: test-state-builtins
test-state-builtins: test-state-observations cshell build/tests/state-builtins.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/state-builtins.json

build/tests/state_builtin_helper: tests/state_builtin_helper.c
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(filter-out -fsanitize=%,$(CFLAGS)) $(filter-out -fsanitize=%,$(LDFLAGS)) -o $@ $< $(LDLIBS)

.PHONY: test-state-observations
test-state-observations: cshell build/tests/state_builtin_helper
	$(PYTHON) tests/state_builtin_observations.py ./cshell build/tests/state_builtin_helper

.PHONY: test-execution-evidence
test-execution-evidence: test-execution-contracts cshell build/tests/execution.json
	$(PYTHON) tests/smoke.py ./cshell --suite build/tests/execution.json

# Host executables remain distinct from cshell builtins and fixture helpers.
build/tests/host_utility_helper: tests/host_utility_helper.c
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(filter-out -fsanitize=%,$(CFLAGS)) $(filter-out -fsanitize=%,$(LDFLAGS)) -o $@ $< $(LDLIBS)

.PHONY: test-host-utilities
test-host-utilities: cshell build/tests/host_utility_helper
	$(PYTHON) tests/host_utilities.py ./cshell build/tests/host_utility_helper --record build/tests/host-utilities-results.json $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)

# Opt-in host qualification. Stock-host evidence remains test-host-utilities.
.PHONY: host-profile test-host-profile
build/host-printf: tools/host-profile/printf.c tools/host-profile/vendor/printf.c build/host-format.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tools/host-profile/printf.c build/host-format.o $(HOST_GNULIB_LIB) -lm $(LDLIBS)

build/host-paths: tools/host-profile/paths.c
	@mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

# Upstream pax uses feature probes and BSD extensions. Keep its own warning
# policy while preserving caller optimisation, debug and sanitizer flags.
HOST_PAX_SOURCES = $(wildcard tools/host-profile/vendor/pax/* tools/host-profile/vendor/pax/.linked/*)
build/host-pax: $(HOST_PAX_SOURCES)
	@mkdir -p build/host-pax-build
	cd build/host-pax-build && CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(filter-out -Werror -Wpedantic -Wshadow,$(CFLAGS))" LDFLAGS="$(LDFLAGS)" LIBS="$(LDLIBS)" sh ../../tools/host-profile/vendor/pax/Build.sh > build.log 2>&1 || { cat build/host-pax-build/build.log; exit 1; }
	cp build/host-pax-build/pax $@

build/host-du: tools/host-profile/du.c
	@mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

# GNU cp's decline result is repaired in source, never translated by a wrapper.
HOST_CP_SOURCES = tools/host-profile/build-cp.sh $(wildcard tools/host-profile/vendor/coreutils/*)
build/host-cp: $(HOST_CP_SOURCES)
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(filter-out -Werror -Wpedantic -Wshadow,$(CFLAGS))" LDFLAGS="$(LDFLAGS)" LIBS="$(LDLIBS)" sh tools/host-profile/build-cp.sh

# The shared source build produces both programs before either is provisioned.
build/host-rm: build/host-cp
	cp build/host-coreutils-build/src/rm $@

# GNU touch plus IANA tzcode supplies Issue 8 signed/next-day TZ transitions.
build/host-touch: build/host-cp tools/host-profile/build-touch.sh $(wildcard tools/host-profile/vendor/tzcode/*)
	@mkdir -p build/host-tzcode
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(filter-out -Werror -Wpedantic -Wshadow,$(CFLAGS))" LDFLAGS="$(LDFLAGS)" LIBS="$(LDLIBS)" sh tools/host-profile/build-touch.sh > build/host-tzcode/build.log 2>&1 || { tail -80 build/host-tzcode/build.log; exit 1; }

# CSH-107: selected GNU creation utilities honor omitted-who copy assignment.
build/host-mkdir: build/host-cp
	env -u MAKEFLAGS -u MFLAGS -u MAKEOVERRIDES $(MAKE) -C build/host-coreutils-build -j4 src/mkdir src/mkfifo > build/host-coreutils-build/creation.log 2>&1 || { cat build/host-coreutils-build/creation.log; exit 1; }
	cp build/host-coreutils-build/src/mkdir $@

build/host-mkfifo: build/host-mkdir
	cp build/host-coreutils-build/src/mkfifo $@

# CSH-110: pinned ln preserves a same-entry symbolic source under -fs.
# Serialize after creation to avoid concurrent writes in the shared build tree.
build/host-ln: build/host-mkfifo
	env -u MAKEFLAGS -u MFLAGS -u MAKEOVERRIDES $(MAKE) -C build/host-coreutils-build -j4 src/ln > build/host-coreutils-build/ln.log 2>&1 || { cat build/host-coreutils-build/ln.log; exit 1; }
	cp build/host-coreutils-build/src/ln $@

# Linux stock mv can report a declined interactive move as failure.
build/host-mv: build/host-ln
	env -u MAKEFLAGS -u MFLAGS -u MAKEOVERRIDES $(MAKE) -C build/host-coreutils-build -j4 src/mv > build/host-coreutils-build/mv.log 2>&1 || { cat build/host-coreutils-build/mv.log; exit 1; }
	cp build/host-coreutils-build/src/mv $@

# Darwin stock id -G uses account membership instead of process credentials.
# Keep the POSIX oracle and select GNU id, whose gnulib reads raw getgroups.
# Serialize with the other targets using this shared vendor build directory.
build/host-id: build/host-mv
	env -u MAKEFLAGS -u MFLAGS -u MAKEOVERRIDES $(MAKE) -C build/host-coreutils-build -j4 src/id > build/host-coreutils-build/id.log 2>&1 || { cat build/host-coreutils-build/id.log; exit 1; }
	cp build/host-coreutils-build/src/id $@

# CSH-115: pinned ls follows operand links for -H block accounting.
build/host-ls: build/host-id
	env -u MAKEFLAGS -u MFLAGS -u MAKEOVERRIDES $(MAKE) -C build/host-coreutils-build -j4 src/ls > build/host-coreutils-build/ls.log 2>&1 || { cat build/host-coreutils-build/ls.log; exit 1; }
	cp build/host-coreutils-build/src/ls $@

host-profile: build/host-id build/host-ls build/host-bc build/host-mv build/host-awk build/host-uudecode build/host-ed build/host-xargs build/host-m4 build/host-patch build/host-test build/host-chmod build/host-newgrp build/host-ln build/host-mkdir build/host-mkfifo build/host-file build/host-touch build/host-rm build/host-printf build/host-paths build/host-pax build/host-du build/host-cp
	$(PYTHON) tools/host-profile/provision.py build/host-profile/bin --cc="$(CC)" --cppflags="$(CPPFLAGS)" --cflags="$(CFLAGS)" --ldflags="$(LDFLAGS)" --ldlibs="$(LDLIBS)" $(if $(HOST_TEXT_PROVIDER_BIN),--text-bin "$(HOST_TEXT_PROVIDER_BIN)")

build/host-chmod: tools/host-profile/chmod.c
	@mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS) $(if $(filter Linux,$(shell uname -s)),-lbsd)

build/host-newgrp-provider.h: host-test-provider-check tools/host-profile/provision.py
	$(PYTHON) tools/host-profile/provision.py $@ --newgrp-header

build/host-newgrp: tools/host-profile/newgrp.c build/host-newgrp-provider.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -Ibuild -o $@ $< $(LDLIBS)

HOST_UUDECODE_LIBS = -lresolv
ifeq ($(shell uname -s),Linux)
HOST_UUDECODE_LIBS += -lbsd
endif

build/host-uudecode: tools/host-profile/uudecode.c tools/host-profile/vendor/uudecode.c
	@mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tools/host-profile/uudecode.c $(HOST_UUDECODE_LIBS) $(LDLIBS)


build/tests/host_printf_faults: tests/host_printf_faults.c tools/host-profile/printf.c tools/host-profile/vendor/printf.c build/host-format.o
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/host_printf_faults.c build/host-format.o $(HOST_GNULIB_LIB) -lm $(LDLIBS)

test-host-profile: test-host-service-codecs test-host-catalogs test-host-filesystem-allocation test-host-inventory test-host-permissions cshell build/tests/host_utility_helper build/tests/host_printf_faults host-profile test-host-terminal-residuals test-host-terminal-effects test-host-terminal-profile test-host-terminal-harness build/tests/host_ed_faults
	$(PYTHON) tests/host_utilities.py ./cshell build/tests/host_utility_helper --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --locale-path "$(abspath build/host-profile/locales)" --strict-gaps --boundaries --printf-faults build/tests/host_printf_faults $(HOST_PROFILE_FLAGS) --record build/tests/host-profile-results.json $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)
	$(PYTHON) tests/host_filesystem.py ./cshell --audit --provider-audit --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-profile.json $(HOST_FILESYSTEM_FLAGS) $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)
	$(PYTHON) tests/host_text.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --boundaries $(HOST_TEXT_FLAGS) --record build/tests/host-text-results.json
	$(PYTHON) -m unittest discover -s tests -p 'test_host_languages.py'
	$(PYTHON) tests/host_languages.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --ed-faults build/tests/host_ed_faults --record build/tests/host-languages-profile-results.json $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)

# Public entry point with only the command input read syscall instrumented.
build/tests/command-read-input.o: src/input.c tests/command_read_faults.h $(INPUT_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/command_read_faults.h -c $< -o $@

build/tests/command_read_faults: tests/command_read_faults.c build/tests/command-read-input.o $(OBJECTS) build/character.o build/stack.o
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/command_read_faults.c build/tests/command-read-input.o $(filter-out build/input.o,$(OBJECTS)) build/character.o build/stack.o $(LDLIBS)

.PHONY: test-execution-contracts
test-execution-contracts: cshell build/tests/command_read_faults build/tests/execute_helper
	$(PYTHON) tests/execution_contracts.py ./cshell build/tests/command_read_faults build/tests/execute_helper

# Shared startup/current character decoding.
build/character.o: src/character.c include/cshell/character.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/character_fixture: tests/character_fixture.c build/lexer.o $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o $(LEXER_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/character_fixture.c build/lexer.o $(LEXER_SUPPORT_OBJECTS) build/character.o build/stack.o $(LDLIBS)

# CSH-057 bounded CHILD_MAX injection; production executable keeps host sysconf.
build/tests/lifecycle-jobs.o: src/jobs.c $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -Dsysconf=csh_lifecycle_sysconf -c $< -o $@

# Observe fork boundaries only in the lifecycle fixture's executor copy.
build/tests/lifecycle-execute.o: src/execute.c $(EXECUTE_HEADERS) tests/retention_trace.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -DCSH_RETENTION_INTERPOSE_FORK -include tests/retention_trace.h -c $< -o $@

build/tests/retention-trace.o: tests/retention_trace.c tests/retention_trace.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/jobs_lifecycle: tests/jobs_lifecycle.c tests/retention_trace.h build/tests/lifecycle-jobs.o build/tests/lifecycle-execute.o build/tests/retention-trace.o $(EXECUTE_OBJECTS) build/character.o build/stack.o
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< build/tests/lifecycle-jobs.o build/tests/lifecycle-execute.o build/tests/retention-trace.o $(filter-out build/jobs.o build/execute.o,$(EXECUTE_OBJECTS)) build/character.o build/stack.o $(LDLIBS)

test-jobs: test-job-retention
.PHONY: test-job-crash-notification
test-jobs: test-job-crash-notification
test-job-crash-notification: build/tests/crash_notification
	./build/tests/crash_notification

build/tests/crash_notification: tests/crash_notification.c tests/crash_notification.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

.PHONY: test-job-retention
test-job-retention: build/tests/jobs_lifecycle
	$(PYTHON) tests/retention_diagnostics.py ./build/tests/jobs_lifecycle

.PHONY: test-retention-diagnostics
test-retention-diagnostics: build/tests/jobs_lifecycle
	$(PYTHON) tests/retention_trace_checks.py ./build/tests/jobs_lifecycle

test: test-retention-diagnostics

test-jobs-pty: test-job-notifications
.PHONY: test-job-notifications
test-job-notifications: build/tests/jobs_lifecycle
	$(PYTHON) tests/smoke.py ./build/tests/jobs_lifecycle --suite tests/fixtures/job-notifications.json --timeout 30

STATE_BUILTIN_FAULT_OBJECTS = build/tests/state-builtin-fault-builtin.o build/tests/state-builtin-fault-utility.o build/tests/state-builtin-fault-state.o
$(STATE_BUILTIN_FAULT_OBJECTS): build/tests/state-builtin-fault-%.o: src/%.c tests/state_builtin_faults.h $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/state_builtin_faults.h -c $< -o $@

build/tests/state-builtin-fault-main.o: src/main.c tests/state_builtin_faults.h $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -DCSHELL_STATE_FAULT_MAIN -include tests/state_builtin_faults.h -c $< -o $@

build/tests/state_builtin_faults: tests/state_builtin_faults.c tests/state_builtin_faults.h build/tests/state-builtin-fault-main.o $(STATE_BUILTIN_FAULT_OBJECTS) $(OBJECTS) build/character.o build/stack.o
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/state_builtin_faults.c build/tests/state-builtin-fault-main.o $(STATE_BUILTIN_FAULT_OBJECTS) $(filter-out build/main.o build/builtin.o build/utility.o build/state.o,$(OBJECTS)) build/character.o build/stack.o $(LDLIBS)

.PHONY: test-state-edges
test-state-edges: cshell build/tests/state_builtin_faults build/tests/state_builtin_helper
	$(PYTHON) tests/state_builtin_edges.py ./cshell build/tests/state_builtin_faults build/tests/state_builtin_helper

test-state-builtins test: test-state-edges

# CSH-049: public main with only redirection open/fstat calls instrumented.
build/tests/redirection-fault-redirect.o: src/redirect.c tests/redirection_faults.h $(EXECUTE_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/redirection_faults.h -c $< -o $@

build/tests/redirection_faults: tests/redirection_faults.c build/tests/redirection-fault-redirect.o $(OBJECTS) build/character.o build/stack.o
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/redirection_faults.c build/tests/redirection-fault-redirect.o $(filter-out build/redirect.o,$(OBJECTS)) build/character.o build/stack.o $(LDLIBS)

.PHONY: test-redirection-edges
test-redirection-edges: build/tests/redirection_faults build/tests/execute_helper
	$(PYTHON) tests/redirection_edges.py build/tests/redirection_faults build/tests/execute_helper

test-execution-evidence test: test-redirection-edges

# CSH-050: real stopped jobs with only permission failure interposed.
build/tests/kill_job_state: tests/kill_job_state.c build/tests/permission-jobs.o $(EXECUTE_OBJECTS) build/character.o build/stack.o
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< build/tests/permission-jobs.o $(filter-out build/jobs.o,$(EXECUTE_OBJECTS)) build/character.o build/stack.o $(LDLIBS)

build/tests/kill-job-state.json: tests/kill_job_state_cases.py
	mkdir -p $(dir $@)
	$(PYTHON) $< $@

.PHONY: test-kill-job-state
test-kill-job-state: build/tests/kill_job_state build/tests/kill-job-state.json
	$(PYTHON) tests/smoke.py ./build/tests/kill_job_state --suite build/tests/kill-job-state.json

test-jobs: test-kill-job-state

# Explicit disposable Linux-root regression; never create or modify accounts.
.PHONY: test-host-probe-timeout
test-host-probe-timeout:
	$(PYTHON) tests/host_probe_timeout.py --record build/tests/host-probe-timeout.json

build/stack.o: src/stack.c include/cshell/stack.h
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -c $< -o $@

build/tests/nesting_fixture: tests/nesting_fixture.c $(EXECUTE_OBJECTS) $(EXECUTE_HEADERS) build/character.o build/stack.o
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(EXECUTE_OBJECTS) build/character.o build/stack.o $(LDLIBS)

.PHONY: test-nesting
test-nesting: cshell build/tests/nesting_fixture
	./build/tests/nesting_fixture
	$(PYTHON) tests/nesting.py ./cshell

test: test-nesting

# CSH-067: public pathname/locale witnesses plus separately labeled injection.
build/tests/locale_probe: tests/locale_probe.c
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

build/tests/pathname-runtime-pathname.o: src/pathname.c tests/pathname_runtime_faults.h $(FIELDS_HEADERS)
	mkdir -p $(dir $@)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) -include tests/pathname_runtime_faults.h -c $< -o $@

build/tests/pathname_runtime_faults: tests/pathname_runtime_faults.c build/tests/pathname-runtime-pathname.o $(OBJECTS) build/character.o build/stack.o
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/pathname_runtime_faults.c build/tests/pathname-runtime-pathname.o $(filter-out build/pathname.o,$(OBJECTS)) build/character.o build/stack.o $(LDLIBS)

.PHONY: test-locale-pathname
test-locale-pathname: cshell build/tests/locale_probe build/tests/pathname_runtime_faults
	$(PYTHON) tests/locale_pathname.py ./cshell build/tests/locale_probe build/tests/pathname_runtime_faults --record build/tests/locale-pathname-results.json

.PHONY: test-host-inventory
test-host-inventory:
	$(PYTHON) tests/host_contract_inventory.py
	$(PYTHON) tests/test_host_contract_inventory.py
	$(PYTHON) tests/test_host_filesystem.py
	$(PYTHON) tests/host_text_contracts.py

# CSH-072: independent direct-exec and public-runtime filesystem witnesses.
.PHONY: test-host-filesystem test-host-filesystem-audit
test-host-filesystem: cshell
	$(PYTHON) -m unittest discover -s tests -p 'test_host_filesystem.py'
	$(PYTHON) tests/host_filesystem.py ./cshell --record build/tests/host-filesystem.json $(HOST_FILESYSTEM_FLAGS)

test-host-filesystem-audit: cshell
	$(PYTHON) tests/host_filesystem.py ./cshell --audit --record build/tests/host-filesystem-audit.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-provider-audit
test-host-filesystem-provider-audit: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --extended-only --provider-audit --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-provider-audit.json $(HOST_FILESYSTEM_FLAGS)

# CSH-080 call-site ENOMEM evidence for the local pathname providers.
build/tests/host_paths_faults: tests/host_paths_faults.c tools/host-profile/paths.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ tests/host_paths_faults.c $(LDLIBS)

.PHONY: test-host-filesystem-allocation
test-host-filesystem-allocation: cshell build/tests/host_paths_faults
	$(PYTHON) tests/host_filesystem_allocation.py ./cshell build/tests/host_paths_faults --record build/tests/host-filesystem-allocation.json $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)

# CSH-084: independently armed private permission and residual oracles.
.PHONY: test-host-filesystem-residual
test-host-filesystem-residual: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --residual-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-residual.json $(HOST_FILESYSTEM_FLAGS)

# CSH-085: independently measured private graphs and timestamp capabilities.
.PHONY: test-host-filesystem-isolated
test-host-filesystem-isolated: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --isolated-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-isolated.json $(HOST_FILESYSTEM_FLAGS)

# CSH-086: owned terminals and independent overwrite decision effects.
.PHONY: test-host-filesystem-interactive
test-host-filesystem-interactive: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --interactive-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-interactive.json $(HOST_FILESYSTEM_FLAGS)

# CSH-087: independent operand and recursive decision effects.
.PHONY: test-host-filesystem-decisions
test-host-filesystem-decisions: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --decisions-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-decisions.json $(HOST_FILESYSTEM_FLAGS)

# CSH-088: pre-exec metadata and exact timestamp oracles.
.PHONY: test-host-filesystem-metadata
test-host-filesystem-metadata: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --metadata-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-metadata.json $(HOST_FILESYSTEM_FLAGS)

# CSH-089: declined children and bounded nested recursive decisions.
.PHONY: test-host-filesystem-recursive
test-host-filesystem-recursive: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --recursive-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-recursive.json $(HOST_FILESYSTEM_FLAGS)

# CSH-090: independently measured total pathname byte boundaries.
.PHONY: test-host-filesystem-path-limits
test-host-filesystem-path-limits: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --path-limits-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-path-limits.json $(HOST_FILESYSTEM_FLAGS)

# CSH-091: physical cwd resolution after private rename/removal.
.PHONY: test-host-filesystem-cwd
test-host-filesystem-cwd: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --cwd-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-cwd.json $(HOST_FILESYSTEM_FLAGS)

# CSH-092: child-only umask and final symbolic creation-mode witnesses.
.PHONY: test-host-filesystem-creation
test-host-filesystem-creation: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --creation-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-creation.json $(HOST_FILESYSTEM_FLAGS)

# CSH-093: independently armed external pathname utility output errors.
.PHONY: test-host-filesystem-output
test-host-filesystem-output: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --output-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-output.json $(HOST_FILESYSTEM_FLAGS)

# CSH-094: inherited-PWD logical fallback after private rename/removal.
.PHONY: test-host-filesystem-cwd-logical
test-host-filesystem-cwd-logical: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --cwd-logical-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-cwd-logical.json $(HOST_FILESYSTEM_FLAGS)

# CSH-095: authored numeric magic boundaries and first-match precedence.
.PHONY: test-host-filesystem-magic
test-host-filesystem-magic: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --magic-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-magic.json $(HOST_FILESYSTEM_FLAGS)

# CSH-096: independently measured calendar timestamps and field selection.
.PHONY: test-host-filesystem-calendar
test-host-filesystem-calendar: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --calendar-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-calendar.json $(HOST_FILESYSTEM_FLAGS)

# CSH-097: reference timestamps, alias graphs and no-create continuation.
.PHONY: test-host-filesystem-reference
test-host-filesystem-reference: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --reference-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-reference.json $(HOST_FILESYSTEM_FLAGS)

# CSH-098: date syntax, exact fractional seconds and fixed timezone interpretation.
.PHONY: test-host-filesystem-datetime
test-host-filesystem-datetime: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --datetime-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-datetime.json $(HOST_FILESYSTEM_FLAGS)

# CSH-099: explicit daylight-saving rules with independently authored UTC fields.
.PHONY: test-host-filesystem-timezone
test-host-filesystem-timezone: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --timezone-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-timezone.json $(HOST_FILESYSTEM_FLAGS)

# CSH-100: Julian and zero-based day rules across leap/common years.
.PHONY: test-host-filesystem-day-rules
test-host-filesystem-day-rules: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --day-rules-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-day-rules.json $(HOST_FILESYSTEM_FLAGS)

# CSH-101: nondefault transition clocks and sub-hour daylight offsets.
.PHONY: test-host-filesystem-transition-times
test-host-filesystem-transition-times: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --transition-times-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-transition-times.json $(HOST_FILESYSTEM_FLAGS)

# CSH-102: authored string escapes, numeric offsets and EOF boundaries.
.PHONY: test-host-filesystem-magic-strings
test-host-filesystem-magic-strings: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --magic-strings-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-magic-strings.json $(HOST_FILESYSTEM_FLAGS)

# Pinned file/libmagic with bounded message-format and one-byte input repairs.
build/host-file: tools/host-profile/build-file.sh $(wildcard tools/host-profile/vendor/file/*)
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(filter-out -Werror -Wpedantic -Wshadow,$(CFLAGS))" LDFLAGS="$(LDFLAGS)" LIBS="$(LDLIBS)" sh tools/host-profile/build-file.sh

.PHONY: test-host-filesystem-magic-messages
test-host-filesystem-magic-messages: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --magic-messages-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-magic-messages.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-magic-types
test-host-filesystem-magic-types: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --magic-types-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-magic-types.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-magic-defaults
test-host-filesystem-magic-defaults: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --magic-defaults-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-magic-defaults.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-link-bytes
test-host-filesystem-link-bytes: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --link-bytes-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-link-bytes.json $(HOST_FILESYSTEM_FLAGS)

# CSH-107: omitted-who symbolic creation modes under independently proved masks.
.PHONY: test-host-filesystem-omitted-who
test-host-filesystem-omitted-who: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --omitted-who-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-omitted-who.json $(HOST_FILESYSTEM_FLAGS)

# CSH-108: bounded mkdir -p graphs and preserved existing objects.
.PHONY: test-host-filesystem-parent-graphs
test-host-filesystem-parent-graphs: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --parent-graphs-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-parent-graphs.json $(HOST_FILESYSTEM_FLAGS)

# CSH-109: rmdir parent graphs and independently proved ancestor denial.
.PHONY: test-host-filesystem-removal
test-host-filesystem-removal: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --removal-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-removal.json $(HOST_FILESYSTEM_FLAGS)

# CSH-110: ln destination graphs and collision continuation.
.PHONY: test-host-filesystem-link-graphs
test-host-filesystem-link-graphs: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --link-graphs-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-link-graphs.json $(HOST_FILESYSTEM_FLAGS)

# CSH-111: independently proved private ln permission boundaries.
.PHONY: test-host-filesystem-link-permissions
test-host-filesystem-link-permissions: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --link-permissions-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-link-permissions.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-touch-permissions
test-host-filesystem-touch-permissions: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --touch-permissions-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-touch-permissions.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-touch-current
test-host-filesystem-touch-current: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --touch-current-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-touch-current.json $(HOST_FILESYSTEM_FLAGS)

# CSH-070 uses private catalogs and a separately selected literal echo policy.
.PHONY: test-host-formatted
build/host-echo-literal: tools/host-profile/echo.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

build/host-profile/catalogs/%.cat: tools/host-profile/catalogs/%.msg
	@mkdir -p $(@D)
	rm -f $@.tmp
	LC_ALL=en_US.UTF-8 gencat $@.tmp $< && mv $@.tmp $@

build/tests/host_printf_resources: tests/host_printf_resources.c tools/host-profile/printf.c tools/host-profile/vendor/printf.c $(HOST_RESOURCE_FORMAT_OBJECT)
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(filter-out -fsanitize=%,$(CFLAGS)) $(filter-out -fsanitize=%,$(LDFLAGS)) -o $@ $< $(HOST_RESOURCE_FORMAT_OBJECT) $(HOST_RESOURCE_FORMAT_LIB) -lm $(LDLIBS)

test-host-formatted: cshell host-profile build/host-echo-literal build/tests/host_printf_resources build/host-profile/catalogs/fr.cat build/host-profile/catalogs/de.cat build/host-profile/catalogs/incomplete.cat build/tests/host_printf_faults
	$(PYTHON) tests/test_host_formatted.py
	$(PYTHON) tests/host_formatted.py --record build/tests/host-formatted.json $(if $(findstring -fsanitize,$(CFLAGS) $(LDFLAGS)),--instrumented)

test-host-profile: test-host-formatted

.PHONY: test-host-formatted-sanitize
build/host-formatted-sanitizer/printf: tools/host-profile/printf.c tools/host-profile/vendor/printf.c build/host-format-sanitizer.o
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) -std=c99 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -o $@ $< build/host-format-sanitizer.o $(HOST_FORMAT_SAN_DIR)/libm4.a -lm $(LDLIBS)

build/host-formatted-sanitizer/echo: tools/host-profile/echo.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) -std=c99 -Wall -Wextra -Wpedantic -g -O1 -fsanitize=address,undefined -fno-omit-frame-pointer -o $@ $< $(LDLIBS)

test-host-formatted-sanitize: cshell build/host-formatted-sanitizer/printf build/host-formatted-sanitizer/echo build/tests/host_printf_resources build/host-profile/catalogs/fr.cat build/host-profile/catalogs/de.cat build/host-profile/catalogs/incomplete.cat build/tests/host_printf_faults
	$(PYTHON) tests/host_formatted.py --sanitizer --record build/tests/host-formatted-sanitize.json

.PHONY: test-host-formatted-contracts
test-host-formatted-contracts: cshell build/host-printf build/host-echo-literal build/tests/host_printf_resources build/tests/host_printf_faults build/host-profile/catalogs/fr.cat build/host-profile/catalogs/de.cat build/host-profile/catalogs/incomplete.cat
	$(PYTHON) tests/test_host_formatted.py
	$(PYTHON) tests/host_formatted.py --scope contracts --record build/tests/host-formatted-contracts.json $(if $(findstring -fsanitize,$(CFLAGS) $(LDFLAGS)),--instrumented)

# Actual interrupted stdio on a private full pipe, normal and test-only copies.
build/tests/host_printf_interrupt: tests/host_formatted_interrupt.c tools/host-profile/printf.c tools/host-profile/vendor/printf.c build/host-format.o
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< build/host-format.o $(HOST_GNULIB_LIB) -lm $(LDLIBS)

build/tests/host_echo_interrupt: tests/host_formatted_interrupt.c tools/host-profile/echo.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -DHOST_FORMATTED_ECHO -o $@ $< $(LDLIBS)

test-host-formatted test-host-formatted-contracts test-host-formatted-sanitize: build/tests/host_printf_interrupt build/tests/host_echo_interrupt

# Explicit Darwin audit: real libc allocator NULL returns, including known
# platform failures. Kept separate from passing bounded formatted contracts.
build/tests/host_formatted_libc_alloc.dylib: tests/host_formatted_libc_alloc.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) -dynamiclib $(LDFLAGS) -o $@ $< $(LDLIBS)

build/tests/host_formatted_libc: tests/host_formatted_libc_main.c tools/host-profile/printf.c tools/host-profile/format.h tools/host-profile/vendor/printf.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

.PHONY: test-host-formatted-libc-audit
test-host-formatted-libc-audit: cshell build/tests/host_formatted_libc_alloc.dylib build/tests/host_formatted_libc
	$(PYTHON) tests/host_formatted_libc.py --record build/tests/host-formatted-libc-audit.json

# Strict declared text/byte subset; audit adds still-unqualified provider contracts.
.PHONY: test-host-text test-host-text-audit test-host-text-harness
test-host-text: cshell
	$(PYTHON) tests/host_text.py ./cshell --boundaries $(HOST_TEXT_FLAGS) --record build/tests/host-text-results.json

test-host-text-audit: cshell
	$(PYTHON) tests/host_text.py ./cshell --boundaries --audit $(HOST_TEXT_FLAGS) --record build/tests/host-text-audit.json

test-host-text-harness:
	$(PYTHON) -m unittest discover -s tests -p 'test_host_text.py'

# Explicit opt-in network fetch/build; never changes the system PATH.
.PHONY: host-text-providers test-host-text-repaired
host-text-providers:
	$(PYTHON) tools/host-profile/text/build.py

test-host-text-repaired: cshell host-text-providers
	$(MAKE) host-profile HOST_TEXT_PROVIDER_BIN="$(abspath build/text-providers/bin)"
	$(PYTHON) tests/host_text.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --boundaries --audit $(HOST_TEXT_FLAGS) --record build/tests/host-text-repaired.json

# Test-only provider interposition. Loader settings apply only after shell exec.
.PHONY: test-host-text-faults test-host-text-native-capacity
build/tests/host_text_faults.so: tests/host_text_faults.c
	@mkdir -p $(@D)
	$(CC) -std=c99 -Wall -Wextra -O2 -fPIC $(if $(filter Darwin,$(shell uname -s)),-dynamiclib,-shared) -o $@ $< $(if $(filter Linux,$(shell uname -s)),-ldl,)

test-host-text-faults: cshell build/tests/host_text_faults.so
	$(PYTHON) tests/host_text_faults.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --library build/tests/host_text_faults.so --record build/tests/host-text-faults.json

test-host-text-native-capacity: cshell
	$(PYTHON) tests/host_text_capacity.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --audit --record build/tests/host-text-native-capacity.json

.PHONY: test-host-permissions
test-host-permissions: cshell host-profile test-host-permissions-harness
	$(PYTHON) tests/host_permissions.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-permissions-results.json $(HOST_PERMISSIONS_FLAGS) $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)

.PHONY: host-test-provider-check
build/host-test-provider.h: host-test-provider-check tools/host-profile/provision.py
	$(PYTHON) tools/host-profile/provision.py $@ --test-header

build/host-test: tools/host-profile/test.c build/host-test-provider.h
	$(CC) $(CPPFLAGS) $(CFLAGS) -Ibuild $(LDFLAGS) -o $@ $< $(LDLIBS)

.PHONY: test-host-permissions-harness
test-host-permissions-harness:
	$(PYTHON) tests/test_host_permissions.py

.PHONY: test-host-terminal
test-host-terminal: cshell build/tests/host_session_records
	$(PYTHON) tests/host_terminal.py ./cshell --record build/tests/host-terminal-results.json $(HOST_TERMINAL_FLAGS)

build/tests/host_session_records: tests/host_session_records.c
	mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

HOST_TERMINAL_ADAPTERS = $(addprefix build/host-terminal-,stty tput tty mesg who)
$(HOST_TERMINAL_ADAPTERS): build/host-terminal-%: tools/host-profile/terminal.c
	mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -DTERMINAL_UTILITY='"$*"' -DTERMINAL_PROVIDER='"$(if $(filter stty,$*),/bin,/usr/bin)/$*"' $(if $(filter tput,$*),-DTERMINAL_TPUT) -o $@ $< $(LDLIBS) $(if $(filter tput,$*),-lncurses)

build/host-write: tools/host-profile/vendor/write.c
	mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -D_DEFAULT_SOURCE -D_DARWIN_C_SOURCE -D_POSIX_C_SOURCE=200809L -o $@ $< $(LDLIBS)

build/host-terminal-tabs: tools/host-profile/tabs.c
	mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS) -lncurses

host-profile: $(HOST_TERMINAL_ADAPTERS) build/host-terminal-tabs build/host-write
.PHONY: test-host-terminal-profile
test-host-terminal-profile: cshell build/tests/host_session_records host-profile
	$(PYTHON) tests/host_terminal.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-terminal-profile-results.json $(HOST_TERMINAL_FLAGS)

.PHONY: test-host-terminal-harness
test-host-terminal-harness: cshell
	$(PYTHON) tests/test_host_terminal.py

.PHONY: test-host-terminal-effects
test-host-terminal-effects: cshell build/tests/host_session_records host-profile
	$(PYTHON) tests/host_terminal_effects.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-terminal-effects.json

.PHONY: test-host-terminal-residuals
test-host-terminal-residuals: cshell build/tests/host_session_records host-profile
	$(PYTHON) tests/host_terminal_residuals.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-terminal-residuals.json $(HOST_TERMINAL_FLAGS)

.PHONY: test-host-languages
test-host-languages: cshell host-profile build/tests/host_ed_faults
	$(PYTHON) -m unittest discover -s tests -p 'test_host_languages.py'
	$(PYTHON) tests/host_languages.py ./cshell --path "$(if $(CSH_TEST_PATH),$(CSH_TEST_PATH),$(abspath build/host-profile/bin):$(shell getconf PATH))" --ed-faults build/tests/host_ed_faults --record build/tests/host-languages-results.json $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)

# Standalone GPL-2.0-or-later ed and LGPL gnulib, never linked into cshell.
HOST_ED_SOURCES = $(wildcard tools/host-profile/vendor/ed/*.c)
HOST_ED_HEADERS = $(wildcard tools/host-profile/vendor/ed/*.h)
build/host-ed: $(HOST_ED_SOURCES) $(HOST_ED_HEADERS) build/host-m4
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) $(HOST_GNULIB_CPPFLAGS) -DPROGVERSION='"1.22.6-cshell.2"' $(LDFLAGS) -o $@ $(HOST_ED_SOURCES) $(HOST_GNULIB_LIB) $(LDLIBS)

build/tests/host_ed_faults: build/host-m4 $(HOST_ED_SOURCES) $(HOST_ED_HEADERS) tests/host_ed_faults.c tests/host_ed_faults.h
	mkdir -p build/tests
	$(CC) $(CPPFLAGS) $(CFLAGS) $(HOST_GNULIB_CPPFLAGS) -DPROGVERSION='"1.22.6-cshell.2-faults"' -include tests/host_ed_faults.h $(LDFLAGS) -o $@ $(HOST_ED_SOURCES) tests/host_ed_faults.c $(HOST_GNULIB_LIB) $(LDLIBS)

HOST_XARGS_SOURCES = $(wildcard tools/host-profile/vendor/xargs/*.c)
HOST_XARGS_HEADERS = $(wildcard tools/host-profile/vendor/xargs/*.h)
build/host-xargs: $(HOST_XARGS_SOURCES) $(HOST_XARGS_HEADERS)
	mkdir -p build
	$(CC) $(CPPFLAGS) $(CFLAGS) -D_POSIX_C_SOURCE=200809L -D_DARWIN_C_SOURCE -D_DEFAULT_SOURCE $(LDFLAGS) -o $@ $(HOST_XARGS_SOURCES) $(LDLIBS)

# M4 includes gnulib portability sources and retains its upstream build system.
build/host-m4: tools/host-profile/build_m4.py $(wildcard tools/host-profile/vendor/m4/*)
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(CFLAGS)" LDFLAGS="$(LDFLAGS)" LIBS="$(LDLIBS)" $(PYTHON) tools/host-profile/build_m4.py

# Pinned GPL-3.0-or-later patch preserves the first backup across repeated hunks.
build/host-patch: tools/host-profile/build_patch.py $(wildcard tools/host-profile/vendor/patch/*)
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(CFLAGS)" LDFLAGS="$(LDFLAGS)" LIBS="$(LDLIBS)" $(PYTHON) tools/host-profile/build_patch.py

# CSH-076: catalog/locale providers, independent consumers, bounded fixtures.
.PHONY: test-host-catalogs test-host-catalog-harness
build/tests/host_catalog_probe: tests/host_catalog_probe.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

test-host-catalog-harness: build/tests/catalog_adapter_fixture build/tests/locale_adapter_fixture
	./build/tests/catalog_adapter_fixture
	./build/tests/locale_adapter_fixture
	$(PYTHON) -m unittest discover -s tests -p 'test_host_catalog*.py'

test-host-catalogs: host-catalog-fixtures cshell host-profile build/tests/host_catalog_probe test-host-catalog-harness
	$(PYTHON) tests/host_catalogs.py ./cshell build/tests/host_catalog_probe --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --locale-path "$(abspath build/host-profile/locales)" --record build/tests/host-catalog-results.json $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)

.PHONY: host-locales test-host-catalog-contracts
host-locales: build/tests/host_catalog_probe
	$(PYTHON) tools/host-profile/provision_locales.py build/tests/host_catalog_probe build/host-profile/locales

test-host-catalog-contracts: test-host-catalogs
	$(PYTHON) tests/host_catalogs.py ./cshell build/tests/host_catalog_probe --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --locale-path "$(abspath build/host-profile/locales)" --scope all --record build/tests/host-catalog-contract-results.json $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)

build/tests/catalog_adapter_fixture: tests/catalog_adapter_fixture.c tools/host-profile/catalog_adapter.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)

# Reusable fixtures for other utility tracks; no shell build or full suite needed.
.PHONY: host-catalog-fixtures
host-catalog-fixtures: host-locales host-profile build/tests/host_catalog_probe
	$(PYTHON) tools/host-profile/provision_catalogs.py build/tests/host_catalog_probe --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" $(if $(findstring -fsanitize,$(LDFLAGS)),--sanitizer)

build/tests/locale_adapter_fixture: tests/locale_adapter_fixture.c tools/host-profile/locale_adapter.c
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CSHELL_CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< $(LDLIBS)


# Service effects are available only in the dedicated disposable image. Native
# qualification invokes only codecs and read-only date formats.
.PHONY: test-host-service-codecs test-host-service-harness docker-test-host-services
test-host-service-codecs: cshell host-profile
	$(PYTHON) tests/host_services.py ./cshell --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-service-codecs.json

test-host-service-harness:
	$(PYTHON) -m unittest discover -s tests -p 'test_host_service*.py'

docker-test-host-services:
	docker build -f tools/host-services/Dockerfile -t cshell-services:local .
	$(PYTHON) tools/host-services/run.py


.PHONY: docker-runtime docker-runtime-test docker-pipeline-build
docker-runtime:
	$(DOCKER) build --target runtime --tag "$(RUNTIME_IMAGE)" .

docker-runtime-test: docker-runtime
	$(PYTHON) tests/container_runtime.py --docker "$(DOCKER)" --image "$(RUNTIME_IMAGE)"

docker-pipeline-build:
	$(DOCKER) build --target test --tag "$(PIPELINE_IMAGE)" .


.PHONY: test-tickets
test-tickets:
	$(PYTHON) tests/test_ticket_registry.py
	$(PYTHON) tools/tickets.py check

# Pinned GNU Awk with explicit POSIX mode and multibyte semantics.
build/host-awk: tools/host-profile/build_awk.py $(wildcard tools/host-profile/vendor/gawk/*)
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(CFLAGS)" LDFLAGS="$(LDFLAGS)" LIBS="$(LDLIBS)" $(PYTHON) tools/host-profile/build_awk.py

# Standalone checked formatter from the already pinned GNU portability archive.
build/host-format.o: $(HOST_FORMAT_SOURCES) build/host-m4
	$(CC) $(CPPFLAGS) $(CFLAGS) $(HOST_GNULIB_CPPFLAGS) -c tools/host-profile/format.c -o $@

build/host-format-plain/build/host-m4: tools/host-profile/build_m4.py $(wildcard tools/host-profile/vendor/m4/*)
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(filter-out -fsanitize=%,$(CFLAGS))" LDFLAGS="$(filter-out -fsanitize=%,$(LDFLAGS))" LIBS="$(LDLIBS)" $(PYTHON) tools/host-profile/build_m4.py --build-root build/host-format-plain

build/host-format-plain.o: $(HOST_FORMAT_SOURCES) build/host-format-plain/build/host-m4
	$(CC) $(CPPFLAGS) $(filter-out -fsanitize=%,$(CFLAGS)) -I$(HOST_FORMAT_PLAIN_DIR) -include $(HOST_FORMAT_PLAIN_DIR)/config.h -c tools/host-profile/format.c -o $@

build/host-format-sanitizer/build/host-m4: tools/host-profile/build_m4.py $(wildcard tools/host-profile/vendor/m4/*)
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(HOST_SAN_FLAGS)" LDFLAGS="-fsanitize=address,undefined" LIBS="$(LDLIBS)" $(PYTHON) tools/host-profile/build_m4.py --build-root build/host-format-sanitizer

build/host-format-sanitizer.o: $(HOST_FORMAT_SOURCES) build/host-format-sanitizer/build/host-m4
	$(CC) $(CPPFLAGS) $(HOST_SAN_FLAGS) -I$(HOST_FORMAT_SAN_DIR) -include $(HOST_FORMAT_SAN_DIR)/config.h -c tools/host-profile/format.c -o $@

build/tests/host_formatted_alloc: tests/host_formatted_alloc_main.c tools/host-profile/printf.c tools/host-profile/vendor/printf.c build/host-format.o
	@mkdir -p $(@D)
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) -o $@ $< build/host-format.o $(HOST_GNULIB_LIB) -lm $(LDLIBS)

.PHONY: test-host-formatted-allocator
test-host-formatted-allocator: cshell build/tests/host_formatted_alloc build/tests/host_formatted_libc_alloc.dylib
	$(PYTHON) tests/host_formatted_libc.py --provider --record build/tests/host-formatted-allocator.json

# GNU bc with the POSIX empty return production retained in generated sources.
build/host-bc: tools/host-profile/build_bc.py $(wildcard tools/host-profile/vendor/bc/*)
	CC="$(CC)" CPPFLAGS="$(CPPFLAGS)" CFLAGS="$(CFLAGS)" LDFLAGS="$(LDFLAGS)" LIBS="$(LDLIBS)" $(PYTHON) tools/host-profile/build_bc.py

.PHONY: test-host-filesystem-touch-objects
test-host-filesystem-touch-objects: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --touch-objects-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-touch-objects.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-blocks
test-host-filesystem-ls-blocks: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-blocks-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-blocks.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-totals
test-host-filesystem-ls-totals: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-totals-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-totals.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-identity
test-host-filesystem-ls-identity: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-identity-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-identity.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-sockets
test-host-filesystem-ls-sockets: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-sockets-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-sockets.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-visibility
test-host-filesystem-ls-visibility: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-visibility-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-visibility.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-recursive
test-host-filesystem-ls-recursive: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-recursive-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-recursive.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-operands
test-host-filesystem-ls-operands: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-operands-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-operands.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-names
test-host-filesystem-ls-names: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-names-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-names.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-output
test-host-filesystem-ls-output: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-output-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-output.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-utf8
test-host-filesystem-ls-utf8: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-utf8-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-utf8.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-stream
test-host-filesystem-ls-stream: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-stream-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-stream.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-long
test-host-filesystem-ls-long: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-long-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-long.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-modes
test-host-filesystem-ls-modes: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-modes-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-modes.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-dates
test-host-filesystem-ls-dates: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-dates-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-dates.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-times
test-host-filesystem-ls-times: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-times-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-times.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-ctime
test-host-filesystem-ls-ctime: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-ctime-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-ctime.json $(HOST_FILESYSTEM_FLAGS)

# CSH-132: size/time sorting precedence and independent long-listing dates.
.PHONY: test-host-filesystem-ls-size
test-host-filesystem-ls-size: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-size-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-size.json $(HOST_FILESYSTEM_FLAGS)

# CSH-133: symlink and referent size sorting with -H/-L.
.PHONY: test-host-filesystem-ls-size-links
test-host-filesystem-ls-size-links: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-size-links-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-size-links.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-time-links
test-host-filesystem-ls-time-links: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-time-links-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-time-links.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-ctime-links
test-host-filesystem-ls-ctime-links: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-ctime-links-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-ctime-links.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-nanosecond-links
test-host-filesystem-ls-nanosecond-links: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-nanosecond-links-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-nanosecond-links.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-sort-precedence
test-host-filesystem-ls-sort-precedence: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-sort-precedence-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-sort-precedence.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-time-selectors
test-host-filesystem-ls-time-selectors: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-time-selectors-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-time-selectors.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-dangling
test-host-filesystem-ls-dangling: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-dangling-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-dangling.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-cyclic
test-host-filesystem-ls-cyclic: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-cyclic-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-cyclic.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-link-limits
test-host-filesystem-ls-link-limits: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-link-limits-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-link-limits.json $(HOST_FILESYSTEM_FLAGS)

.PHONY: test-host-filesystem-ls-recursive-cycles
test-host-filesystem-ls-recursive-cycles: cshell host-profile
	$(PYTHON) tests/host_filesystem.py ./cshell --ls-recursive-cycles-only --path "$(abspath build/host-profile/bin):$(shell getconf PATH)" --record build/tests/host-filesystem-ls-recursive-cycles.json $(HOST_FILESYSTEM_FLAGS)
