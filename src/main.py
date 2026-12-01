import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from lark import Lark, Transformer
from lark.exceptions import UnexpectedInput, VisitError

GRAMMAR_PATH = Path(__file__).with_name("grammar.lark")

class ConfigTransformer(Transformer):
    def __init__(self):
        super().__init__()
        self.constants = {}

    def start(self, items):
        return list(items)

    def number(self, items):
        return int(str(items[0]), 8)

    def array(self, items):
        return list(items)

    def constant(self, items):
        expression = str(items[0])
        name = expression[2:-2]

        if name not in self.constants:
            raise ValueError(f"Константа '{name}' не объявлена.")

        return self.constants[name]

    def declaration(self, items):
        name = str(items[0])
        value = items[1]
        self.constants[name] = value
        return name, value

def add_xml_value(parent, value):
    if isinstance(value, list):
        element = ET.SubElement(parent, "array")

        for item in value:
            add_xml_value(element, item)
        return

    element = ET.SubElement(parent, "number")
    element.text = str(value)

def main():
    source = sys.stdin.read()

    try:
        grammar = GRAMMAR_PATH.read_text(encoding="utf-8")
        parser = Lark(grammar, parser="lalr")

        tree = parser.parse(source)
        declarations = ConfigTransformer().transform(tree)

    except FileNotFoundError:
        print(
            f"Ошибка: не найден файл {GRAMMAR_PATH}.",
            file=sys.stderr,
        )
        return 1

    except UnexpectedInput as error:
        print("Синтаксическая ошибка.", file=sys.stderr)
        print(source.splitlines()[error.line - 1], file=sys.stderr)
        return 1

    except VisitError as error:
        print(
            f"Ошибка вычисления константы: {error.orig_exc}",
            file=sys.stderr,
        )
        return 1

    root = ET.Element("config")

    for name, value in declarations:
        element = ET.SubElement(root, name)
        add_xml_value(element, value)

    ET.indent(root, space="  ")

    xml_data = ET.tostring(
        root,
        encoding="utf-8",
        xml_declaration=True,
    )
    sys.stdout.buffer.write(xml_data + b"\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())