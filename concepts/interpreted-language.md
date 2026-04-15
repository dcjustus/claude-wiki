# interpreted-language

An interpreted language is one where programs are executed directly by an interpreter — a program that reads and evaluates source code (or a bytecode intermediate) at runtime, rather than compiling it to native machine code in advance.

The distinction is not absolute: many "interpreted" languages compile to bytecode internally (Python to `.pyc`, Ruby to YARV instructions), and JIT compilers blur the line further.

## Characteristics

- Typically faster development cycles (no compile step)
- Dynamic typing is common (but not required)
- Easier runtime introspection and metaprogramming
- Generally slower execution than ahead-of-time compiled code

## Examples

Python, Ruby, JavaScript (V8 JIT-compiles it), PHP, Perl, R.

## Modern reality

The interpreter/compiler distinction matters less than it once did. V8 and SpiderMonkey JIT-compile JavaScript to near-native speed. PyPy does the same for Python. The more meaningful axis today is often static vs. dynamic typing.
