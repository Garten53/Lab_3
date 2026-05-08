import ast
import sys
from collections import defaultdict


class ClassInfo:
    def __init__(self, name):
        self.name = name
        self.bases = []
        self.methods = set()
        self.attributes = set()
        self.hidden_methods = set()
        self.visible_methods = set()
        self.hidden_attributes = set()
        self.visible_attributes = set()
        self.references = set()


def is_hidden(name):
    return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))


def get_base_name(base):
    if isinstance(base, ast.Name):
        return base.id
    elif isinstance(base, ast.Attribute):
        return base.attr
    return None


def collect_self_attributes(node):
    attrs = set()

    for child in ast.walk(node):
        if isinstance(child, ast.Attribute):
            if isinstance(child.value, ast.Name) and child.value.id == "self":
                attrs.add(child.attr)

    return attrs


def collect_references(node, class_names, current_class):
    refs = set()

    for child in ast.walk(node):
        if isinstance(child, ast.Name):
            if child.id in class_names and child.id != current_class:
                refs.add(child.id)

    return refs


def parse_classes(filename):
    with open(filename, "r", encoding="utf-8") as file:
        tree = ast.parse(file.read())

    class_nodes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
    class_names = {node.name for node in class_nodes}

    classes = {}

    for node in class_nodes:
        info = ClassInfo(node.name)

        for base in node.bases:
            base_name = get_base_name(base)
            if base_name:
                info.bases.append(base_name)

        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                method_name = item.name
                info.methods.add(method_name)

                if is_hidden(method_name):
                    info.hidden_methods.add(method_name)
                else:
                    info.visible_methods.add(method_name)

                attrs = collect_self_attributes(item)
                info.attributes.update(attrs)

            elif isinstance(item, (ast.Assign, ast.AnnAssign)):
                targets = []

                if isinstance(item, ast.Assign):
                    targets = item.targets
                elif isinstance(item, ast.AnnAssign):
                    targets = [item.target]

                for target in targets:
                    if isinstance(target, ast.Name):
                        info.attributes.add(target.id)

        for attr in info.attributes:
            if is_hidden(attr):
                info.hidden_attributes.add(attr)
            else:
                info.visible_attributes.add(attr)

        info.references = collect_references(node, class_names, node.name)

        classes[info.name] = info

    return classes


def calculate_dit(classes):
    def depth(class_name, visited=None):
        if visited is None:
            visited = set()

        if class_name in visited:
            return 0

        visited.add(class_name)

        bases = classes[class_name].bases

        if not bases:
            return 0

        max_depth = 0

        for base in bases:
            if base in classes:
                max_depth = max(max_depth, 1 + depth(base, visited))
            else:
                max_depth = max(max_depth, 1)

        return max_depth

    return {name: depth(name) for name in classes}


def calculate_noc(classes):
    children = defaultdict(int)

    for class_name, info in classes.items():
        for base in info.bases:
            if base in classes:
                children[base] += 1

    return {name: children[name] for name in classes}


def get_all_ancestors(class_name, classes):
    result = set()

    for base in classes[class_name].bases:
        if base in classes:
            result.add(base)
            result.update(get_all_ancestors(base, classes))

    return result


def get_all_descendants(class_name, classes):
    result = set()

    for name, info in classes.items():
        if class_name in info.bases:
            result.add(name)
            result.update(get_all_descendants(name, classes))

    return result


def calculate_mood_metrics(classes):
    total_methods = 0
    hidden_methods = 0

    total_attributes = 0
    hidden_attributes = 0

    inherited_methods_total = 0
    available_methods_total = 0

    inherited_attributes_total = 0
    available_attributes_total = 0

    overridden_methods_total = 0
    possible_polymorphic_total = 0

    coupling_pairs = set()

    for class_name, info in classes.items():
        total_methods += len(info.methods)
        hidden_methods += len(info.hidden_methods)

        total_attributes += len(info.attributes)
        hidden_attributes += len(info.hidden_attributes)

        ancestors = get_all_ancestors(class_name, classes)

        ancestor_methods = set()
        ancestor_attributes = set()

        for ancestor in ancestors:
            ancestor_methods.update(classes[ancestor].methods)
            ancestor_attributes.update(classes[ancestor].attributes)

        inherited_methods = ancestor_methods - info.methods
        inherited_attributes = ancestor_attributes - info.attributes

        available_methods = info.methods | inherited_methods
        available_attributes = info.attributes | inherited_attributes

        inherited_methods_total += len(inherited_methods)
        available_methods_total += len(available_methods)

        inherited_attributes_total += len(inherited_attributes)
        available_attributes_total += len(available_attributes)

        overridden_methods = info.methods & ancestor_methods
        overridden_methods_total += len(overridden_methods)

        new_methods = info.methods - ancestor_methods
        descendants_count = len(get_all_descendants(class_name, classes))
        possible_polymorphic_total += len(new_methods) * descendants_count

        for ref in info.references:
            if ref in classes and ref != class_name:
                coupling_pairs.add((class_name, ref))

    tc = len(classes)

    mhf = hidden_methods / total_methods if total_methods else 0
    ahf = hidden_attributes / total_attributes if total_attributes else 0
    mif = inherited_methods_total / available_methods_total if available_methods_total else 0
    aif = inherited_attributes_total / available_attributes_total if available_attributes_total else 0
    pof = overridden_methods_total / possible_polymorphic_total if possible_polymorphic_total else 0
    cof = len(coupling_pairs) / (tc * (tc - 1)) if tc > 1 else 0

    return {
        "MHF": mhf,
        "AHF": ahf,
        "MIF": mif,
        "AIF": aif,
        "POF": pof,
        "COF": cof,
    }


def print_results(classes):
    dit = calculate_dit(classes)
    noc = calculate_noc(classes)
    mood = calculate_mood_metrics(classes)

    print("=== КЛАСИ У МОДУЛІ ===")
    for class_name, info in classes.items():
        print(f"\nКлас: {class_name}")
        print(f"Батьківські класи: {info.bases if info.bases else 'немає'}")
        print(f"Методи: {sorted(info.methods)}")
        print(f"Атрибути: {sorted(info.attributes)}")
        print(f"DIT: {dit[class_name]}")
        print(f"NOC: {noc[class_name]}")

    print("\n=== MOOD-МЕТРИКИ ДЛЯ БІБЛІОТЕКИ ===")
    for name, value in mood.items():
        print(f"{name}: {value:.3f}")


def main():
    if len(sys.argv) < 2:
        print("Використання: python oop_metrics.py sample_library.py")
        return

    filename = sys.argv[1]
    classes = parse_classes(filename)
    print_results(classes)


if __name__ == "__main__":
    main()