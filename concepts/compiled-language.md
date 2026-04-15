# compiled-language

A compiled language is a programming language whose implementations are typically compilers — programs that translate source code into machine code or intermediate representations before the program is run.

The compilation step happens once; the resulting binary can be distributed and run without requiring the original source code or a language runtime (beyond OS libraries).

## Advantages

- Generally faster execution than interpreted languages
- Errors caught at compile time rather than runtime
- Optimizations can be applied during compilation

## Examples

C, C++, Rust, Go, Fortran, Ada. Java occupies an interesting middle ground: it compiles to bytecode that runs on the JVM (a virtual machine), which is itself either interpreted or JIT-compiled.

## Trade-offs

Longer development cycles due to the compile step. Less dynamic than interpreted languages — runtime code generation is harder (though not impossible via JIT).
