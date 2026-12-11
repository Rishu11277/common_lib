"""Translate a typed Python sketch to native Arduino C++."""
import argparse
import ast
import json
import math
from pathlib import Path


TYPES = {
    "int": "int",
    "float": "float",
    "bool": "bool",
    "str": "const char*",
    "UInt8": "uint8_t", "UInt16": "uint16_t", "UInt32": "uint32_t",
    "Int8": "int8_t", "Int16": "int16_t", "Int32": "int32_t",
    "double": "double",
    "ULong": "unsigned long",
}

OPERATORS = {
    ast.Add: "+", ast.Sub: "-", ast.Mult: "*", ast.Div: "/", ast.LShift: "<<",
    ast.RShift: ">>", ast.BitAnd: "&", ast.BitOr: "|", ast.BitXor: "^",
    ast.Invert: "~",
    ast.Eq: "==", ast.NotEq: "!=", ast.Lt: "<", ast.LtE: "<=",
    ast.Gt: ">", ast.GtE: ">=", ast.USub: "-", ast.UAdd: "+", ast.Not: "!",
    ast.And: "&&", ast.Or: "||",
}


SENSOR_API = {"init_sensors", "read_temperature", "set_tds_temperature", "read_tds"}
SENSOR_BRIDGE = """\
#include <DallasTemperature.h>
#include <GravityTDS.h>
#include <OneWire.h>

static DallasTemperature* temperature_probe;
static GravityTDS tds_sensor;

static void init_sensors(int temperature_pin, int tds_pin, float reference, float adc_range) {
  static OneWire wire(temperature_pin);
  static DallasTemperature probe(&wire);
  temperature_probe = &probe;
  probe.begin();
  probe.setWaitForConversion(false);
  probe.requestTemperatures();

  tds_sensor.setPin(tds_pin);
  tds_sensor.setAref(reference);
  tds_sensor.setAdcRange(adc_range);
  tds_sensor.begin();
}

static float read_temperature() {
  const float temperature = temperature_probe->getTempCByIndex(0);
  temperature_probe->requestTemperatures();
  return temperature;
}

static void set_tds_temperature(float temperature) {
  tds_sensor.setTemperature(temperature);
}

static float read_tds() {
  tds_sensor.update();
  return tds_sensor.getTdsValue();
}
"""


class Unsupported(ValueError):
    def __init__(self, node, detail=None):
        super().__init__(f"{node.lineno}:{node.col_offset + 1}: "
                         f"{detail or 'unsupported ' + type(node).__name__}")


def operator(node, op):
    if type(op) not in OPERATORS:
        raise Unsupported(node, f"unsupported operator {type(op).__name__}")
    return OPERATORS[type(op)]


def literal(node):
    value = node.value
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, str):
        if "\0" in value:
            raise Unsupported(node, "embedded NUL in string")
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, float) and not math.isfinite(value):
        raise Unsupported(node, "use NAN for a non-finite value")
    if type(value) in (int, float):
        return repr(value)
    raise Unsupported(node)


def expression(node):
    match node:
        case ast.Name(id=name):
            return name
        case ast.Constant():
            return literal(node)
        case ast.Attribute(value=base, attr=name):
            return f"{expression(base)}.{name}"
        case ast.Subscript(value=base, slice=index):
            return f"{expression(base)}[{expression(index)}]"
        case ast.BinOp(left=left, op=op, right=right):
            return f"({expression(left)} {operator(node, op)} {expression(right)})"
        case ast.UnaryOp(op=op, operand=value):
            return f"({operator(node, op)}{expression(value)})"
        case ast.BoolOp(op=op, values=values):
            return "(" + f" {operator(node, op)} ".join(map(expression, values)) + ")"
        case ast.Compare(left=left, ops=[op], comparators=[right]):
            return f"({expression(left)} {operator(node, op)} {expression(right)})"
        case ast.IfExp(test=test, body=yes, orelse=no):
            return f"({expression(test)} ? {expression(yes)} : {expression(no)})"
        case ast.Call(func=ast.Name(id="ord"), args=[ast.Constant(value=value)], keywords=[]):
            if isinstance(value, str) and len(value) == 1 and value.isascii():
                return str(ord(value))
        case ast.Call(func=func, args=args, keywords=[]):
            return f"{expression(func)}({', '.join(map(expression, args))})"
    raise Unsupported(node)


def declaration(annotation, name):
    if isinstance(annotation, ast.Name):
        if annotation.id == "Sample":
            return f"float (*{name})()"
        if annotation.id in TYPES:
            return f"{TYPES[annotation.id]} {name}"
    raise Unsupported(annotation, "use a supported scalar type annotation")


def annotated_assignment(node):
    name = node.target.id
    annotation = node.annotation
    if isinstance(annotation, ast.Subscript) and isinstance(annotation.value, ast.Name):
        if annotation.value.id == "Final":
            return f"constexpr {declaration(annotation.slice, name)} = {expression(node.value)};"
        array_types = {"FloatArray": "float", "IntArray": "int", "BoolArray": "bool",
                       "ByteArray": "uint8_t", "ULongArray": "unsigned long"}
        if annotation.value.id in array_types:
            element_type = array_types[annotation.value.id]
            size = expression(annotation.slice)
            if isinstance(annotation.slice, ast.Constant) and (
                    type(annotation.slice.value) is not int or annotation.slice.value <= 0):
                raise Unsupported(node, "array size must be a positive integer")
            if isinstance(node.value, ast.List) and node.value.elts:
                if not isinstance(annotation.slice, ast.Constant) or len(node.value.elts) != annotation.slice.value:
                    raise Unsupported(node, "literal initializer needs a matching literal array size")
                elements = ", ".join(map(expression, node.value.elts))
                return f"{element_type} {name}[{size}] = {{{elements}}};"
            match node.value:
                case ast.BinOp(left=ast.List(elts=[ast.Constant(value=0)]),
                               op=ast.Mult(), right=count) if expression(count) == size:
                    return f"{element_type} {name}[{size}] = {{}};"
            raise Unsupported(node, "use a list literal or [0] * the declared size")
    return f"{declaration(annotation, name)} = {expression(node.value)};"


def signature(node):
    args = node.args
    if (node.decorator_list or args.posonlyargs or args.kwonlyargs or args.vararg
            or args.kwarg or args.defaults or getattr(node, "type_params", [])):
        raise Unsupported(node, "functions need plain positional arguments")
    if any(arg.annotation is None for arg in args.args) or node.returns is None:
        raise Unsupported(node, "annotate every argument and the return type")
    parameters = ", ".join(declaration(arg.annotation, arg.arg) for arg in args.args)
    returns_void = isinstance(node.returns, ast.Constant) and node.returns.value is None
    result = f"void {node.name}" if returns_void else declaration(node.returns, node.name)
    return f"{result}({parameters})"


def body(nodes, depth):
    return "\n".join(line for node in nodes for line in statement(node, depth))


def range_loop(node, name, args, nodes, depth):
    first, stop = ("0", expression(args[0])) if len(args) == 1 else map(expression, args[:2])
    # Evaluate range bounds once, before the first iteration.
    end = f"pyarduino_end_{node.lineno}"
    pad = "  " * depth
    comparison = "<"
    increment = f"++{name}"
    if len(args) == 3:
        try:
            step = ast.literal_eval(args[2])
        except (ValueError, TypeError):
            step = None
        if type(step) is not int or step == 0:
            raise Unsupported(args[2], "range step must be a nonzero integer literal")
        comparison = "<" if step > 0 else ">"
        increment = f"{name} += {step}"
    return (
        f"for (int {name} = {first}, {end} = {stop}; {name} {comparison} {end}; {increment}) {{\n"
        f"{body(nodes, depth + 1)}\n{pad}}}"
    )


def statement(node, depth):
    pad = "  " * depth
    match node:
        case ast.AnnAssign(target=ast.Name(), value=value) if value is not None:
            line = annotated_assignment(node)
        case ast.Assign(targets=[(ast.Name() | ast.Subscript()) as target], value=value):
            line = f"{expression(target)} = {expression(value)};"
        case ast.AugAssign(target=target, op=op, value=value) if isinstance(op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift)):
            line = f"{expression(target)} {operator(node, op)}= {expression(value)};"
        case ast.Expr(value=ast.Constant(value=str())):
            return []
        case ast.Expr(value=ast.Call() as call):
            line = expression(call) + ";"
        case ast.Return(value=value):
            line = "return;" if value is None else f"return {expression(value)};"
        case ast.Global():
            return []
        case ast.Break():
            line = "break;"
        case ast.Continue():
            line = "continue;"
        case ast.Pass():
            line = ";"
        case ast.FunctionDef() if depth == 0:
            line = f"{signature(node)} {{\n{body(node.body, 1)}\n}}"
        case ast.If(test=test, body=yes, orelse=no):
            line = f"if ({expression(test)}) {{\n{body(yes, depth + 1)}\n{pad}}}"
            if no:
                line += f" else {{\n{body(no, depth + 1)}\n{pad}}}"
        case ast.While(test=test, body=nodes, orelse=[]):
            line = f"while ({expression(test)}) {{\n{body(nodes, depth + 1)}\n{pad}}}"
        case ast.For(target=ast.Name(id=name), iter=ast.Call(func=ast.Name(id="range"),
                     args=args, keywords=[]), body=nodes, orelse=[]) if len(args) in (1, 2, 3):
            line = range_loop(node, name, args, nodes, depth)
        case ast.For(target=ast.Name(id=name), iter=ast.Name(id=array), body=nodes, orelse=[]):
            line = f"for (auto {name} : {array}) {{\n{body(nodes, depth + 1)}\n{pad}}}"
        case _:
            raise Unsupported(node)
    return [f"#line {node.lineno}", pad + line]


def module_parts(tree):
    """Collect declarations and the imports that affect generated C++."""
    declarations = []
    functions = []
    arduino_imports = set()
    for index, node in enumerate(tree.body):
        match node:
            case ast.Expr(value=ast.Constant(value=str())) if index == 0:
                continue
            case ast.ImportFrom(module="arduino", level=0, names=names) if all(
                alias.asname is None and alias.name != "*" for alias in names
            ):
                arduino_imports.update(alias.name for alias in names)
            case ast.ImportFrom(module="typing", level=0, names=[ast.alias(name="Final", asname=None)]):
                continue
            case ast.FunctionDef():
                functions.append(node)
            case ast.AnnAssign() if not functions:
                declarations.append(node)
            case _:
                raise Unsupported(node, "put annotated globals before functions and use supported imports")
    return declarations, functions, arduino_imports


def translate(source, filename, bridge=None):
    tree = ast.parse(source, filename=filename)
    compile(tree, filename, "exec")
    declarations, functions, arduino_imports = module_parts(tree)
    includes = "#include <Arduino.h>"
    if bridge:
        includes += f"\n#include {json.dumps(bridge)}"
    elif SENSOR_API & arduino_imports:
        includes += "\n\n" + SENSOR_BRIDGE
    prototypes = "\n".join(signature(node) + ";" for node in functions)
    return (f"// Generated from {Path(filename).name}. Edit the Python source.\n{includes}\n"
            f"#line 1 {json.dumps(filename)}\n{body(declarations, 0)}\n"
            f"{prototypes}\n{body(functions, 0)}\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--bridge", help="Optional C++ header for board-specific functions")
    args = parser.parse_args()
    try:
        if args.source.resolve() == args.output.resolve():
            raise ValueError("source and output must differ")
        result = translate(args.source.read_text(encoding="utf-8"), str(args.source), args.bridge)
        args.output.write_text(result, encoding="utf-8")
    except (OSError, SyntaxError, ValueError) as error:
        parser.exit(1, f"{args.source}: {error}\n")


if __name__ == "__main__":
    main()
