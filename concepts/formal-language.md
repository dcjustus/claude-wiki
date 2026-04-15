# formal-language

A formal language is a set of strings whose symbols are taken from an alphabet and whose well-formed members are defined by precise grammatical rules. Formal languages are foundational in mathematics, logic, and computer science.

Unlike natural languages, formal languages are defined unambiguously and studied independently of meaning (semantics is added separately).

## Chomsky hierarchy

Formal languages are classified by the expressive power of the grammars needed to generate them:

| Type | Grammar | Automaton |
|------|---------|-----------|
| 3 | Regular | Finite automaton |
| 2 | Context-free | Pushdown automaton |
| 1 | Context-sensitive | Linear-bounded automaton |
| 0 | Unrestricted | Turing machine |

## Applications

- Programming language syntax is typically context-free
- Regular expressions define regular languages
- Proof theory uses formal languages to represent mathematical statements
- Type systems are formal languages over types
