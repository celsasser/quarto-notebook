import re
import textwrap

COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
CLASS_NAME = re.compile(r"\.(-?[A-Za-z_][\w-]*)")
STRING = re.compile(r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'")
NEGATION = re.compile(r":not\([^()]*\)")
NESTED_AT_RULES = ("@media", "@supports", "@layer", "@container")


class Stylesheet:
    """Plain CSS reduced to {selector: {property: value}}, with later rules winning.

    A rule inside @media and the like is keyed by the at-rule and its selector together. Rules that have
    no selector, such as @font-face and @import, are kept as text in `statements`.
    """

    def __init__(self, css):
        self.rules = {}
        self.statements = []
        self._places = {}
        self._parse(COMMENT.sub("", css), ())

    def _parse(self, css, context):
        position = 0
        while True:
            opening = self._find(css, "{;", position)
            if opening < 0:
                return
            if css[opening] == ";":
                self._add_statement(css[position : opening + 1])
                position = opening + 1
                continue
            prelude = " ".join(css[position:opening].split())
            closing = self._block_end(css, opening)
            body = css[opening + 1 : closing]
            if prelude.startswith(NESTED_AT_RULES):
                self._parse(body, (*context, prelude))
            elif prelude.startswith("@"):
                self._add_statement(css[position : closing + 1])
            else:
                self._add(prelude, body, context)
            position = closing + 1

    def _add_statement(self, text):
        text = text.strip()
        if text.startswith("@") and not text.startswith("@charset"):
            self.statements.append(text)

    def _add(self, prelude, body, context):
        declarations = self._declarations(body)
        for selector in map(self._selector_normalize, self._split(prelude, ",")):
            key = " ".join((*context, selector))
            self._places[key] = (context, selector)
            rule = self.rules.setdefault(key, {})
            for name, value in declarations.items():
                rule.pop(name, None)
                rule[name] = value

    @classmethod
    def _declarations(cls, body):
        declarations = {}
        for declaration in cls._split(body, ";"):
            name, separator, value = declaration.partition(":")
            if separator:
                declarations[name.strip().lower()] = " ".join(value.split())
        return declarations

    @staticmethod
    def _selector_normalize(selector):
        spaced = re.sub(r"\s*([>+~])\s*", r"\1", " ".join(selector.split()))
        return re.sub(r"(?<!:):(before|after)\b", r"::\1", spaced)

    @staticmethod
    def _scan(css, position):
        """Yield (index, character, depth) outside strings, where depth counts parentheses."""
        depth = 0
        while position < len(css):
            character = css[position]
            if character in "\"'":
                match = STRING.match(css, position)
                position = match.end() if match else position + 1
                continue
            if character == "(":
                depth += 1
            elif character == ")":
                depth = max(depth - 1, 0)
            yield position, character, depth
            position += 1

    @classmethod
    def _find(cls, css, targets, position):
        matches = (index for index, character, depth in cls._scan(css, position) if depth == 0 and character in targets)
        return next(matches, -1)

    @classmethod
    def _block_end(cls, css, opening):
        level = 0
        for index, character, _ in cls._scan(css, opening):
            if character == "{":
                level += 1
            elif character == "}":
                level -= 1
                if level == 0:
                    return index
        return len(css)

    @classmethod
    def _split(cls, text, separator):
        parts, start = [], 0
        for index, character, depth in cls._scan(text, 0):
            if character == separator and depth == 0:
                parts.append(text[start:index])
                start = index + 1
        parts.append(text[start:])
        return [part.strip() for part in parts if part.strip()]

    @property
    def class_names(self):
        return {name for selector in self.rules for name in selector_classes(selector)}

    def rules_for_classes(self, class_names):
        return {selector: rule for selector, rule in self.rules.items() if selector_classes(selector) & class_names}

    def effective(self, selector):
        """A rule without the declarations that only repeat the same selector minus its :not()."""
        rule = self.rules.get(selector, {})
        base = self.rules.get(NEGATION.sub("", selector), {}) if NEGATION.search(selector) else {}
        return {name: value for name, value in rule.items() if base.get(name) != value}

    def render(self, rules):
        """CSS text for some of this stylesheet's rules, back inside their at-rules."""
        return "\n".join(self._render_rule(*self._places[key], declarations) for key, declarations in rules.items())

    @staticmethod
    def _render_rule(context, selector, declarations):
        body = "".join(f"  {name}: {value};\n" for name, value in declarations.items())
        block = f"{selector} {{\n{body}}}\n"
        for prelude in reversed(context):
            block = f"{prelude} {{\n{textwrap.indent(block, '  ')}}}\n"
        return block


def selector_classes(selector):
    return set(CLASS_NAME.findall(STRING.sub("", selector)))


def differences(before, after):
    """Yield (selector, property, old, new) for every declaration that is not the same in both."""
    for selector in sorted(before.rules.keys() | after.rules.keys()):
        old, new = before.effective(selector), after.effective(selector)
        for name in sorted(old.keys() | new.keys()):
            if old.get(name) != new.get(name) and not name.startswith("--quarto-scss-export"):
                yield selector, name, old.get(name), new.get(name)
