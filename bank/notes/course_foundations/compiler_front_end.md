---
id: note_course_compiler_front_end
title: From source text to an abstract syntax tree
graph: cs
course_code: CSX22
authorship: project
as_of: "2026-12-02"
covers:
  - {skill: compiler_phases, w: 0.15}
  - {skill: tokens_lexemes_patterns, w: 0.20}
  - {skill: lexer_conflict_resolution, w: 0.15}
  - {skill: recursive_descent, w: 0.25}
  - {skill: ast_construction, w: 0.25}
sources:
  - title: Crafting Interpreters, chapter 4 on scanning
    url: https://craftinginterpreters.com/scanning.html
    licence: Author-hosted reference link
  - title: Crafting Interpreters, chapter 6 on parsing expressions
    url: https://craftinginterpreters.com/parsing-expressions.html
    licence: Author-hosted reference link
---

A compiler front end usually reads source characters, groups them into tokens, parses the tokens and checks programme meaning against language rules. A token has a category such as identifier or number. The lexeme is the actual text that matched the token category. For example, `total` and `price` are different lexemes that both have the identifier token category. A parser usually works with token categories and keeps useful values and source locations.

A lexer often chooses the longest matching prefix. If two rules match the same number of characters, their priority resolves the tie. For example, when a toy language has an `if` keyword, the source characters `ifx` form one identifier when its rules allow that spelling. The identifier consumes more characters than the keyword. The stand-alone lexeme `if` can win a tie through the keyword rule. Keeping spaces out of the token sequence generally simplifies parsing, while the lexer can still remember positions for error messages.

## Parse according to the grammar

A recursive-descent parser uses functions that recognise grammar categories. To give multiplication higher precedence than addition, parse a product inside the addition function. A product consumes a primary expression followed by zero or more multiplication operations. A primary recognises a number, an identifier or a parenthesised expression. The addition function consumes a product followed by zero or more additions. A loop that combines each new operand with the tree built so far gives left associativity.

An abstract syntax tree keeps the structure needed later. Parentheses usually disappear as nodes because their effect survives in the shape of the tree. A type checker can then visit the tree and verify the operand types of each operator. Syntax and typing are separate concerns. An expression may parse correctly and still violate a type rule.

## Worked example

For `total + price * 2`, the tokens are identifier, plus, identifier, star, number and end of input. The parser produces `Add(Name(total), Multiply(Name(price), Number(2)))`. Multiplication appears beneath addition because the product parser consumes `price * 2` before the addition parser attaches it.

For `(total + price) * 2`, the parenthesised primary produces an addition tree. That tree becomes the left child of multiplication. The names and operators are the same, but the operations are grouped differently.

## Check yourself

Draw the tree for `a + b + c * d` under these rules. The result is `Add(Add(a, b), Multiply(c, d))`. Check how many tokens remain after the parse. If a parser returns a tree while leaving an unexpected token behind, it has recognised only a prefix of the expression.

Further reading [scanning](https://craftinginterpreters.com/scanning.html) and [parsing expressions](https://craftinginterpreters.com/parsing-expressions.html).
