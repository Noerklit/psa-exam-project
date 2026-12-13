# This grammar is based on the formal javascript grammar for ANTLR v4 that is based on the https://262.ecma-international.org/5.1/
# Original grammar found here: https://github.com/antlr/grammars-v4/blob/master/javascript/ecmascript/ECMAScript.g4
# The conversion from ANTLR grammar to a python grammar compatible with the GrammarFuzzer, was done in tandem with
# Gemini and Claude.

# Updated grammar extending ES5.1 with supported ES6 constructs and cheap ES5 gaps
# for use with Fuzzingbook's GrammarFuzzer and jsparser_sut.

es5_grammar = {
    "<start>": ["<program>"],
    "<program>": ["<sourceElements>", ""],
    "<sourceElements>": [
        "<sourceElement>",
        "<sourceElement>\n<sourceElements>",
    ],
    "<sourceElement>": [
        "<statement>",
        "<functionDeclaration>",
        "<lexicalDeclaration>",
        "<comment>",
    ],

    # Comments (cheap ES5 coverage)
    "<comment>": [
        "// <commentText>\n",
        "/* <commentText> */",
    ],
    "<commentText>": [
        "",
        "a",
        "1",
        " ",
        "a <commentText>",
    ],

    # Statements
    "<statement>": [
        "<block>",
        "<variableStatement>",
        "<emptyStatement>",
        "<expressionStatement>",
        "<ifStatement>",
        "<iterationStatement>",
        "<withStatement>",
        "<labelledStatement>",
        "<switchStatement>",
        "<throwStatement>",
        "<tryStatement>",
        "<debuggerStatement>",
    ],
    "<block>": [
        "{ }",
        "{ <statementList> }",
    ],
    "<loopBody>": [
        "<statement>",
        "{ <statementList> <breakStatement> }",
        "{ <statementList> <continueStatement> }",
    ],
    "<statementList>": [
        "<statement>",
        "<statement> <statementList>",
    ],
    "<variableStatement>": [
        "var <variableDeclarationList><eos>",
    ],
    "<variableDeclarationList>": [
        "<variableDeclaration>",
        "<variableDeclaration>, <variableDeclarationList>",
    ],
    "<variableDeclaration>": [
        "<identifier>",
        "<identifier> <initialiser>",
    ],
    "<initialiser>": [
        "= <singleExpression>",
        "= <arrowFunction>",
    ],
    "<emptyStatement>": [
        ";",
    ],
    "<expressionStatement>": [
        "<expressionSequence><eos>",
    ],
    "<ifStatement>": [
        "if (<expressionSequence>) <statement>",
        "if (<expressionSequence>) <statement> else <statement>",
    ],
    "<iterationStatement>": [
        "do <loopBody> while (<expressionSequence>)<eos>",
        "while (<expressionSequence>) <loopBody>",
        "for (<optExpressionSequence>; <optExpressionSequence>; <optExpressionSequence>) <loopBody>",
        "for (var <variableDeclarationList>; <optExpressionSequence>; <optExpressionSequence>) <loopBody>",
        "for (let <variableDeclarationList>; <optExpressionSequence>; <optExpressionSequence>) <loopBody>",
        "for (<lhs> in <expressionSequence>) <loopBody>",
        "for (var <variableDeclaration> in <expressionSequence>) <statement>",
        "for (let <identifier> in <expressionSequence>) <statement>",
    ],
    "<optExpressionSequence>": [
        "",
        "<expressionSequence>",
    ],
    "<continueStatement>": [
        "continue<eos>",
        "continue <identifier><eos>",
    ],
    "<breakStatement>": [
        "break<eos>",
        "break <identifier><eos>",
    ],
    "<returnStatement>": [
        "return<eos>",
        "return <expressionSequence><eos>",
    ],
    "<withStatement>": [
        "with (<expressionSequence>) <statement>",
    ],
    "<switchStatement>": [
        "switch (<expressionSequence>) <caseBlock>",
    ],
    "<caseBlock>": [
        "{ }",
        "{ <caseClauses> }",
        "{ <defaultClause> }",
        "{ <caseClauses> <defaultClause> }",
        "{ <defaultClause> <caseClauses> }",
        "{ <caseClauses> <defaultClause> <caseClauses> }",
    ],
    "<caseClauses>": [
        "<caseClause>",
        "<caseClause> <caseClauses>",
    ],
    "<caseClause>": [
        "case <expressionSequence>: ",
        "case <expressionSequence>: <statementList>",
    ],
    "<defaultClause>": [
        "default: ",
        "default: <statementList>",
    ],
    "<labelledStatement>": [
        "<identifier>: <statement>",
        "<identifier>: for (<optExpressionSequence>; <optExpressionSequence>; <optExpressionSequence>) <loopBody>",
    ],
    "<throwStatement>": [
        "throw <expressionSequence><eos>",
    ],
    "<tryStatement>": [
        "try <block> <catchProduction>",
        "try <block> <finallyProduction>",
        "try <block> <catchProduction> <finallyProduction>",
    ],
    "<catchProduction>": [
        "catch (<identifier>) <block>",
    ],
    "<finallyProduction>": [
        "finally <block>",
    ],
    "<debuggerStatement>": [
        "debugger<eos>",
    ],

    # ES6 Lexical Declarations (let / const)
    "<lexicalDeclaration>": [
        "let <variableDeclarationList><eos>",
        "const <constDeclarationList><eos>",
    ],
    "<constDeclarationList>": [
        "<constDeclaration>",
        "<constDeclaration>, <constDeclarationList>",
    ],
    "<constDeclaration>": [
        "<identifier> <initialiser>",
    ],

    # Functions & Arrow Functions
    "<functionDeclaration>": [
        "function <identifier>(<optFormalParameterList>) { <functionBody> }",
    ],
    "<optFormalParameterList>": [
        "",
        "<formalParameterList>",
    ],
    "<formalParameterList>": [
        "<identifier>",
        "<identifier>, <formalParameterList>",
    ],
    "<functionBody>": [
        "",
        "<sourceElements>",
        "<sourceElements>\n<returnStatement>",
        "<returnStatement>",
    ],
    "<arrowFunction>": [
        "<identifier> => <arrowBody>",
        "(<optFormalParameterList>) => <arrowBody>",
    ],
    "<arrowBody>": [
        "<literal>",
        "<identifier>",
        "(<singleExpression>)",
        "{ <functionBody> }",
    ],

    # Arrays & Objects
    "<arrayLiteral>": [
        "[ ]",
        "[ <elision> ]",
        "[ <elementList> ]",
        "[ <elementList>, ]",
        "[ <elementList>, <elision> ]",
    ],
    "<elementList>": [
        "<optElision><singleExpression>",
        "<optElision><singleExpression>, <elementList>",
    ],
    "<optElision>": [
        "",
        "<elision>",
    ],
    "<elision>": [
        ",",
        ", <elision>",
    ],
    "<objectLiteral>": [
        "{ }",
        "{ <propertyNameAndValueList> }",
        "{ <propertyNameAndValueList>, }",
    ],
    "<propertyNameAndValueList>": [
        "<propertyAssignment>",
        "<propertyAssignment>, <propertyNameAndValueList>",
    ],
    "<propertyAssignment>": [
        "<propertyName>: <singleExpression>",
        "<propertyName>: <arrowFunction>",
        "[<singleExpression>]: <singleExpression>",
        "<identifier>",
        "<propertyName>() { <functionBody> }",
        "get <propertyName>() { <functionBody> }",
        "set <propertyName>(<propertySetParameterList>) { <functionBody> }",
    ],
    "<propertyName>": [
        "<identifierName>",
        "<stringLiteral>",
        "<numericLiteral>",
    ],
    "<propertySetParameterList>": [
        "<identifier>",
    ],

    # Template Literals (ES6)
    "<templateLiteral>": [
        "`<templateChars>`",
        "`<templateChars>${<expressionSequence>}<templateChars>`",
    ],
    "<templateChars>": [
        "",
        "<templateChar><templateChars>",
    ],
    "<templateChar>": [
        "a",
        "b",
        " ",
        "1",
        "\\n",
        "\\t",
        "\\u{41}",
    ],

    # Arguments, Left-Hand Sides & Expressions
    "<lhs>": [
        "<identifier>",
        "<identifier>[<expressionSequence>]",
        "<identifier>.<identifierName>",
    ],
    "<arguments>": [
        "()",
        "(<argumentList>)",
    ],
    "<argumentList>": [
        "<singleExpression>",
        "<singleExpression>, <argumentList>",
        "<arrowFunction>",
        "<arrowFunction>, <argumentList>",
    ],
    "<expressionSequence>": [
        "<singleExpression>",
        "<singleExpression>, <expressionSequence>",
    ],
    "<singleExpression>": [
        "function (<optFormalParameterList>) { <functionBody> }",
        "function <identifier>(<optFormalParameterList>) { <functionBody> }",
        "<arrowFunction>",
        "<singleExpression>[<expressionSequence>]",
        "<singleExpression>.<identifierName>",
        "<singleExpression><arguments>",
        "<singleExpression><templateLiteral>",
        "new <singleExpression>",
        "new <singleExpression><arguments>",
        "<lhs>++",
        "<lhs>--",
        "++ <lhs>",
        "-- <lhs>",
        "delete <singleExpression>",
        "void <singleExpression>",
        "typeof <singleExpression>",
        "+ <singleExpression>",
        "- <singleExpression>",
        "~ <singleExpression>",
        "! <singleExpression>",
        "<singleExpression> * <singleExpression>",
        "<singleExpression> / <singleExpression>",
        "<singleExpression> % <singleExpression>",
        "<singleExpression> + <singleExpression>",
        "<singleExpression> - <singleExpression>",
        "<singleExpression> << <singleExpression>",
        "<singleExpression> >> <singleExpression>",
        "<singleExpression> >>> <singleExpression>",
        "<singleExpression> < <singleExpression>",
        "<singleExpression> > <singleExpression>",
        "<singleExpression> <= <singleExpression>",
        "<singleExpression> >= <singleExpression>",
        "<singleExpression> instanceof <singleExpression>",
        "<singleExpression> in <singleExpression>",
        "<singleExpression> == <singleExpression>",
        "<singleExpression> != <singleExpression>",
        "<singleExpression> === <singleExpression>",
        "<singleExpression> !== <singleExpression>",
        "<singleExpression> & <singleExpression>",
        "<singleExpression> ^ <singleExpression>",
        "<singleExpression> | <singleExpression>",
        "<singleExpression> && <singleExpression>",
        "<singleExpression> || <singleExpression>",
        "<singleExpression> ? <singleExpression> : <singleExpression>",
        "(<lhs> = <singleExpression>)",
        "(<lhs> <assignmentOperator> <singleExpression>)",
        "this",
        "<identifier>",
        "<literal>",
        "<arrayLiteral>",
        "<objectLiteral>",
        "(<expressionSequence>)",
    ],
    "<assignmentOperator>": [
        "*=", "/=", "%=", "+=", "-=", "<<=", ">>=", ">>>=", "&=", "^=", "|=",
    ],

    # Literals, Identifiers & Tokens
    "<literal>": [
        "null",
        "<booleanLiteral>",
        "<stringLiteral>",
        "<templateLiteral>",
        "<regularExpressionLiteral>",
        "<numericLiteral>",
    ],
    "<booleanLiteral>": [
        "true",
        "false",
    ],
    "<numericLiteral>": [
        "<decimalLiteral>",
        "<hexIntegerLiteral>",
        "<octalIntegerLiteral>",
        "<binaryIntegerLiteral>",
        "<es6OctalIntegerLiteral>",
    ],
    "<decimalLiteral>": [
        "<decimalIntegerLiteral>.<decimalDigits><optExponentPart>",
        ".<decimalDigits><optExponentPart>",
        "<decimalIntegerLiteral><optExponentPart>",
    ],
    "<decimalIntegerLiteral>": [
        "0",
        "<nonZeroDigit>",
        "<nonZeroDigit><decimalDigits>",
    ],
    "<decimalDigits>": [
        "<decimalDigit>",
        "<decimalDigit><decimalDigits>",
    ],
    "<decimalDigit>": ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
    "<nonZeroDigit>": ["1", "2", "3", "4", "5", "6", "7", "8", "9"],
    "<optExponentPart>": [
        "",
        "e<decimalDigits>",
        "e+<decimalDigits>",
        "e-<decimalDigits>",
        "E<decimalDigits>",
        "E+<decimalDigits>",
        "E-<decimalDigits>",
    ],
    "<hexIntegerLiteral>": [
        "0x<hexDigits>",
        "0X<hexDigits>",
    ],
    "<hexDigits>": [
        "<hexDigit>",
        "<hexDigit><hexDigits>",
    ],
    "<hexDigit>": [
        "0", "1", "2", "3", "4", "5", "6", "7", "8", "9",
        "a", "b", "c", "d", "e", "f", "A", "B", "C", "D", "E", "F",
    ],
    "<octalIntegerLiteral>": [
        "0<octalDigits>",
    ],
    "<es6OctalIntegerLiteral>": [
        "0o<octalDigits>",
        "0O<octalDigits>",
    ],
    "<binaryIntegerLiteral>": [
        "0b<binaryDigits>",
        "0B<binaryDigits>",
    ],
    "<binaryDigits>": [
        "<binaryDigit>",
        "<binaryDigit><binaryDigits>",
    ],
    "<binaryDigit>": ["0", "1"],
    "<octalDigits>": [
        "<octalDigit>",
        "<octalDigit><octalDigits>",
    ],
    "<octalDigit>": ["0", "1", "2", "3", "4", "5", "6", "7"],

    "<stringLiteral>": [
        '"<doubleStringChars>"',
        "'<singleStringChars>'",
    ],
    "<doubleStringChars>": [
        "",
        "<doubleStringChar><doubleStringChars>",
    ],
    "<doubleStringChar>": [
        "a", "b", " ", "1", "\\n", "\\r", "\\t", "\\b", "\\f", "\\v",
        "\\0", "\\101", '\\"', "\\\\", "\\x41", "\\u0041", "\\u{41}",
    ],
    "<singleStringChars>": [
        "",
        "<singleStringChar><singleStringChars>",
    ],
    "<singleStringChar>": [
        "a", "b", " ", "1", "\\n", "\\r", "\\t", "\\b", "\\f", "\\v",
        "\\0", "\\101", "\\'", "\\\\", "\\x41", "\\u0041", "\\u{41}",
    ],

    "<regularExpressionLiteral>": [
        "/<regexBody>/<regexFlags>",
    ],
    "<regexBody>": [
        "<regexFirstChar>",
        "<regexFirstChar><regexChars>",
    ],
    "<regexChars>": [
        "<regexChar>",
        "<regexChar><regexChars>",
    ],
    "<regexFirstChar>": [
        "a", "b", "0", "\\d", "\\w", "[a-z]", ".",
    ],
    "<regexChar>": [
        "a", "b", "0", "*", "+", "?", "\\s", "[0-9]",
    ],
    "<regexFlags>": [
        "",
        "g",
        "i",
        "m",
        "gim",
    ],

    "<identifierName>": [
        "<identifier>",
        "<reservedWord>",
    ],
    "<identifier>": [
        "<identifierStart>",
        "<identifierStart><identifierParts>",
    ],
    "<identifierParts>": [
        "<identifierPart>",
        "<identifierPart><identifierParts>",
    ],
    "<identifierStart>": [
        "a", "b", "c", "x", "y", "z", "A", "Z", "$", "_", "\\u0061",
    ],
    "<identifierPart>": [
        "<identifierStart>", "0", "1", "9",
    ],
    "<reservedWord>": [
        "<keyword>",
        "<futureReservedWord>",
        "null",
        "<booleanLiteral>",
    ],
    "<keyword>": [
        "break", "do", "instanceof", "typeof", "case", "else", "new", "var",
        "catch", "finally", "return", "void", "continue", "for", "switch",
        "while", "debugger", "function", "this", "with", "default", "if",
        "throw", "delete", "in", "try",
    ],
    "<futureReservedWord>": [
        "class", "enum", "extends", "super", "const", "export", "import",
        "implements", "let", "private", "public", "interface", "package",
        "protected", "static", "yield",
    ],
    "<eos>": [
        ";",
        "\n",
    ],
}