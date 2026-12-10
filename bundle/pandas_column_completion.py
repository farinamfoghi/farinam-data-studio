"""Complete real Pandas column labels in the local VS Code Jupyter kernel."""
import ast
import io
import re
import sys
import textwrap
import tokenize

from IPython.core.completer import SimpleCompletion, context_matcher


_MARKER = "__farinam_ipython_column_cursor_794a__"
_CLOSE = {"(": ")", "[": "]", "{": "}"}
_COLUMN_KEYWORDS = {
    "sort_values": {"by"},
    "groupby": {"by"},
    "drop": {"columns"},
    "dropna": {"subset"},
    "drop_duplicates": {"subset"},
    "duplicated": {"subset"},
    "rename": {"columns"},
    "merge": {"on", "left_on", "right_on"},
    "merge_ordered": {"on", "left_on", "right_on", "left_by", "right_by"},
    "merge_asof": {"on", "left_on", "right_on", "by", "left_by", "right_by"},
    "join": {"on"},
    "query": {"expr"},
    "eval": {"expr"},
    "pivot": {"index", "columns", "values"},
    "pivot_table": {"index", "columns", "values"},
    "melt": {"id_vars", "value_vars"},
    "set_index": {"keys"},
    "filter": {"items"},
    "explode": {"column"},
    "nlargest": {"columns"},
    "nsmallest": {"columns"},
    "value_counts": {"subset"},
    "reindex": {"columns"},
}
_POSITIONAL_COLUMNS = {
    "sort_values": "by", "groupby": "by", "query": "expr", "eval": "expr",
    "drop_duplicates": "subset", "duplicated": "subset", "melt": "id_vars",
    "set_index": "keys", "filter": "items", "explode": "column", "value_counts": "subset",
}
_MODULE_TABLE_FUNCTIONS = {"merge", "merge_ordered", "merge_asof", "pivot", "pivot_table", "melt"}


_PLOTLY_CHARTS = frozenset({
    "scatter", "scatter_3d", "scatter_geo", "scatter_map", "scatter_matrix",
    "line", "line_3d", "line_geo", "line_map", "bar", "histogram", "box", "violin",
    "strip", "ecdf", "density_heatmap", "density_contour", "pie", "area",
    "sunburst", "treemap", "funnel", "funnel_area", "choropleth", "choropleth_map",
})
_PLOTLY_COLUMNS = frozenset({
    "x", "y", "z", "color", "size", "symbol", "text", "hover_name", "hover_data",
    "facet_row", "facet_col", "animation_frame", "animation_group", "line_group",
    "line_dash", "names", "values", "lat", "lon", "locations", "dimensions",
    "path", "ids", "parents", "base", "pattern_shape", "custom_data", "error_x",
    "error_y", "error_x_minus", "error_y_minus",
})


def _tokens(text):
    stream = tokenize.generate_tokens(io.StringIO(text).readline)
    try:
        yield from stream
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return


def _probe(source):
    """Replace the open string with a marker and close incomplete delimiters."""
    lines = source.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    for quote in ('"', "'"):
        stack = []
        statement_start = 0
        for token in _tokens(source + quote):
            if token.type == tokenize.NEWLINE and token.end[0] < len(offsets):
                statement_start = offsets[token.end[0]]
            elif token.type == tokenize.OP:
                if token.string in _CLOSE:
                    stack.append(_CLOSE[token.string])
                elif token.string in _CLOSE.values():
                    if not stack or stack.pop() != token.string:
                        break
            elif token.type == tokenize.STRING and token.string.startswith(quote):
                end = offsets[token.end[0] - 1] + token.end[1]
                if end != len(source) + 1 or token.start[0] != token.end[0]:
                    continue
                start = offsets[token.start[0] - 1] + token.start[1]
                fragment = source[start + 1:]
                prefix = source[statement_start:start] + repr(_MARKER)
                suffix = "".join(reversed(stack))
                # Prefer a dictionary key or the first element of a tuple when only its opener exists.
                if stack and stack[-1] == "}":
                    variants = (": None", "")
                elif stack and stack[-1] == ")" and source[statement_start:start].rstrip().endswith("("):
                    variants = (",", "")
                else:
                    variants = ("",)
                for middle in variants:
                    try:
                        tree = ast.parse(textwrap.dedent(prefix + middle + suffix).lstrip())
                        return tree, fragment, quote
                    except SyntaxError:
                        continue
                break
    return None


def _contains(parent, child):
    return any(node is child for node in ast.walk(parent))


def _named_columns(node, namespace, frame_type):
    # Do not evaluate user expressions or access a subclass's custom properties.
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        if node.func.attr == "groupby":
            node = node.func.value
    if isinstance(node, ast.Name):
        value = namespace.get(node.id)
        if type(value) is frame_type:
            return [name for name in value.columns if type(name) is str]
    return None


def _field_is_cursor(value, cursor, *, mapping=False):
    if isinstance(value, ast.Dict):
        return mapping and any(key is cursor for key in value.keys)
    if isinstance(value, (ast.List, ast.Tuple)):
        return any(item is cursor for item in value.elts)
    return value is cursor


def _module_pandas_call(node, namespace):
    pandas = sys.modules.get("pandas")
    if pandas is None:
        return None
    if isinstance(node.func, ast.Attribute):
        receiver = node.func.value
        if isinstance(receiver, ast.Name) and namespace.get(receiver.id) is pandas:
            return node.func.attr
    elif isinstance(node.func, ast.Name):
        function = namespace.get(node.func.id)
        return next((name for name in sorted(_MODULE_TABLE_FUNCTIONS)
                     if function is vars(pandas).get(name) and function is not None), None)
    return None


def _method_columns(node, cursor, namespace, frame_type):
    module_method = _module_pandas_call(node, namespace)
    if module_method is not None and module_method not in _MODULE_TABLE_FUNCTIONS:
        return None
    if module_method is None and not isinstance(node.func, ast.Attribute):
        return None
    method = module_method or node.func.attr
    keywords = {kw.arg: kw.value for kw in node.keywords if kw.arg is not None}
    is_merge = method in {"merge", "merge_ordered", "merge_asof"}
    if module_method:
        table = node.args[0] if node.args else keywords.get("left" if is_merge else "data")
        positional = node.args[1:]
    else:
        table = node.func.value
        positional = node.args

    if method in {"agg", "aggregate"}:
        mapping = positional[0] if positional else keywords.get("func")
        selected = isinstance(mapping, ast.Dict) and _field_is_cursor(mapping, cursor, mapping=True)
        selected = selected or any(isinstance(value, ast.Tuple) and value.elts and value.elts[0] is cursor
                                   for key, value in keywords.items() if key != "func")
        return (_named_columns(table, namespace, frame_type), False) if selected else None
    if method not in _COLUMN_KEYWORDS:
        return None
    target = next((kw for kw in _COLUMN_KEYWORDS[method] if kw in keywords
                   and _field_is_cursor(keywords[kw], cursor, mapping=method == "rename")), None)
    if target is None and method in _POSITIONAL_COLUMNS and positional:
        if _field_is_cursor(positional[0], cursor):
            target = _POSITIONAL_COLUMNS[method]
    if target is None and method in {"nlargest", "nsmallest"} and len(positional) > 1:
        if _field_is_cursor(positional[1], cursor):
            target = "columns"
    if target is None:
        return None
    left = _named_columns(table, namespace, frame_type)
    if not is_merge or target in {"left_on", "left_by"}:
        return left, method in {"query", "eval"}
    right_arg = positional[0] if positional else keywords.get("right")
    right = _named_columns(right_arg, namespace, frame_type)
    if target in {"right_on", "right_by"}:
        return right, False
    if left is None or right is None:
        return None
    shared = set(right)
    return [name for name in left if name in shared], False


def _plotly_columns(node, cursor, namespace, frame_type):
    express = sys.modules.get("plotly.express")
    if express is None:
        return None
    if isinstance(node.func, ast.Name):
        function = namespace.get(node.func.id)
        is_chart = any(function is vars(express).get(name) for name in _PLOTLY_CHARTS
                       if name in vars(express))
    elif isinstance(node.func, ast.Attribute):
        receiver = node.func.value
        from_express = isinstance(receiver, ast.Name) and namespace.get(receiver.id) is express
        from_plotly = (isinstance(receiver, ast.Attribute) and receiver.attr == "express"
                       and isinstance(receiver.value, ast.Name)
                       and namespace.get(receiver.value.id) is sys.modules.get("plotly"))
        is_chart = node.func.attr in _PLOTLY_CHARTS and (from_express or from_plotly)
    else:
        return None
    if not is_chart:
        return None
    keywords = {kw.arg: kw.value for kw in node.keywords if kw.arg is not None}
    for key in keywords.keys() & _PLOTLY_COLUMNS:
        value = keywords[key]
        fields = value.elts if isinstance(value, (ast.List, ast.Tuple)) else (
            value.keys if isinstance(value, ast.Dict) else [value])
        if any(field is cursor for field in fields):
            frame = keywords.get("data_frame", node.args[0] if node.args else None)
            return _named_columns(frame, namespace, frame_type), False
    return None


def _context_columns(tree, namespace, frame_type):
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    cursor = next((node for node in parents if isinstance(node, ast.Constant)
                   and node.value == _MARKER), None)
    node = cursor
    while node in parents:
        node = parents[node]
        if isinstance(node, ast.Subscript) and _contains(node.slice, cursor):
            receiver = node.value
            if isinstance(receiver, ast.Attribute) and receiver.attr in {"loc", "at", "iloc", "iat"}:
                if (receiver.attr in {"iloc", "iat"} or not isinstance(node.slice, ast.Tuple)
                    or len(node.slice.elts) < 2 or not _contains(node.slice.elts[1], cursor)):
                    return None
                receiver = receiver.value
            return _named_columns(receiver, namespace, frame_type), False
        if isinstance(node, ast.Call):
            plotly = _plotly_columns(node, cursor, namespace, frame_type)
            if plotly is not None:
                return plotly
            return _method_columns(node, cursor, namespace, frame_type)
    return None


def _query_fragment(fragment):
    pieces = fragment.split("`")
    if len(pieces) % 2 == 0:
        return "`" + pieces[-1], True
    # Ignore query variables and quoted string values.
    plain = "".join(pieces[::2])
    if plain.count("'") % 2 or plain.count('"') % 2:
        return None
    match = re.search(r"(?<![\w@])([^\W\d]\w*)$", fragment)
    if match:
        return match[1], False
    return ("", False) if not fragment or fragment[-1] in " ([&|~" else None


def _escape(text, quote):
    return (text.replace("\\", "\\\\").replace(quote, "\\" + quote)
            .replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t"))


def column_matches(source, namespace):
    pandas = sys.modules.get("pandas")
    if pandas is None or not source or len(source) > 40000:
        return None
    probe = _probe(source)
    if probe is None:
        return None
    tree, fragment, quote = probe
    resolved = _context_columns(tree, namespace, pandas.DataFrame)
    if resolved is None or resolved[0] is None:
        return None
    columns, query = resolved
    label_prefix = fragment
    use_backticks = False
    if query:
        plain = fragment.split("`")
        if len(plain) % 2 and "".join(plain[::2]).count("'") % 2 == 0 and \
           "".join(plain[::2]).count('"') % 2 == 0:
            variable = re.search(r"(?<![\w@])@([^\W\d]\w*|)$", fragment)
            if variable:
                typed = variable[1]
                names = [name for name in namespace if not name.startswith("_")
                         and name.isidentifier() and name.startswith(typed)]
                return typed, sorted(names)[:150]
        match = _query_fragment(fragment)
        if match is None:
            return None
        fragment, use_backticks = match
        label_prefix = fragment.lstrip("`")
    elif "\\" in fragment:
        try:
            label_prefix = ast.literal_eval(quote + fragment + quote)
        except (ValueError, SyntaxError):
            return None
    names = []
    for name in dict.fromkeys(columns):
        if not name or not name.casefold().startswith(label_prefix.casefold()):
            continue
        if query:
            if "`" in name:
                continue
            if use_backticks or not name.isidentifier():
                name = "`" + name + "`"
        names.append(_escape(name, quote))
        if len(names) == 150:
            break
    return fragment, names


def install(shell):
    if shell is None or type(shell).__name__ != "ZMQInteractiveShell":
        return False
    matchers = getattr(getattr(shell, "Completer", None), "custom_matchers", None)
    if not isinstance(matchers, list):
        return False

    @context_matcher(priority=110, identifier="farinam.pandas-columns")
    def matcher(context):
        lines = context.full_text.split("\n")
        prefix_lines = lines[:context.cursor_line]
        prefix = "\n".join([*prefix_lines, context.text_until_cursor])
        result = column_matches(prefix, shell.user_ns)
        if not result or not result[1]:
            return {"completions": []}
        fragment, names = result
        following = lines[context.cursor_line][len(context.text_until_cursor):]
        if fragment.startswith("`") and following.startswith("`"):
            names = [name.removesuffix("`") for name in names]
        return {
            "completions": [SimpleCompletion(name, type="field") for name in names],
            "matched_fragment": fragment,
            "suppress": True,
        }

    matchers[:] = [old for old in matchers if getattr(old, "matcher_identifier", None) != "farinam.pandas-columns"]
    matchers.append(matcher)
    return True
