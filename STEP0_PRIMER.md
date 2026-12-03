# Step 0: Primer (sketch)

An optional card before step 1. It explains the terms that steps 1 to 6 use. Each group is one
collapsed `<details>` section. A visitor who knows the terms clicks "Skip" or `>` and goes to step 1.

## Card structure

```
Step 0 (optional): Primer
  One sentence: "Skip this card if you know JSON, JSON Schema and JSON-LD."
  [Skip to step 1]

  > A. For beginners: the web and JSON
  > B. Essentials: instance, schema, validation
  > C. Essentials: linked data and the knowledge graph
  > D. Good to know: editor support and forms
```

Order: A and B are the base for C. D depends on B. A visitor with web experience starts at B.

## Groups, topics and must-have content

Coverage column: where steps 1 to 6 (`src/oold_playground/data/guide.yaml`) or the snippet notes
(`src/oold_playground/data/notes.yaml`) already cover the topic.

### A. For beginners: the web and JSON

| Topic | Must-have content | Coverage |
|---|---|---|
| Web standards | Open, shared rules (W3C, IETF) that let independent systems exchange data. JSON, JSON Schema and JSON-LD are such rules. | Missing |
| Web resource | Anything that has a web address (IRI/URL). The address identifies it globally. | Step 4, one sentence. The primer repeats it on purpose. |
| Web document | A resource that you can retrieve as a file, for example a JSON document. | Missing |
| JSON | Text format with objects (`{key: value}`), arrays, strings, numbers, booleans, null. Keys are local names, they have no meaning outside the document. | Missing |

### B. Essentials: instance, schema, validation

| Topic | Must-have content | Coverage |
|---|---|---|
| Instance document | A JSON document with the data of one thing, for example Alice. | Implicit (panel labels only) |
| Schema document | A JSON document that describes which keys, types and required keys instances of one kind have. | Note `json_schema`, step 2 |
| Relation instance - schema | One schema, many instances. The instance points to its schema with `$schema`. Comparison with object orientation: the schema is similar to a class, the instance is similar to an object of that class. | Step 1 (HasSchema edge), no explanation of the relation |
| Inheritance and composition | A schema can extend another schema (`allOf`, OO-LD inheritance) or embed another schema as a property type (`$ref`), similar to inheritance and composition of classes. One sentence only; the playground does not use either. | Missing (open, see "Open points") |
| `$schema` reference | Key in the instance with the address of its schema. Tools such as validators and editors like VS Code read it to find the schema (see group D). | Step 1 inserts it, does not say what it does |
| JSON Schema | The standard vocabulary for schema documents: `type`, `properties`, `required`. | Note `json_schema`, step 2 |
| Validation | A validator checks an instance against its schema and reports each violation. Valid means: the structure fits, not that the content is true. Example: the schema defines `age` with `"type": "number"`, the instance has `"age": "32"` (a string) instead of `"age": 32`, and the validator reports a type error. | Step 2 and note mention it, no example of an error |

### C. Essentials: linked data and the knowledge graph

| Topic | Must-have content | Coverage |
|---|---|---|
| JSON-LD | JSON plus a `@context`. The context maps local keys to global IRIs, so other systems understand the keys. | Note `context`, step 3 |
| IDs | `id` (mapped to `@id`) gives the document a global address. Another document links to it by writing that address as a value. | Steps 4 and 5 |
| Typing | A type says what kind of value or thing something is. Two forms. JSON Schema `type`: data type of a value (string, number, object). Linked data type (`@type`, `rdf:type`): the class of a thing (Person). Both are the same idea at different levels; in most programming languages a data type such as string is also a class. In this playground the class comes from `$schema`; instances have no `@type`. `'@type': '@id'` in a context means "this value is an IRI". | Missing |
| Knowledge graph | A set of things and their relations, stored as triples. The graph panel shows it. | Missing as a term, the panel shows one |
| Node | One thing with an id (Alice, ACME Inc.) or one schema. | Implicit in steps 1, 4 |
| Edge | One relation between two nodes, labelled with the predicate. | Steps 1, 5 |
| Triple | Subject, predicate (property), object. Example: Alice, schema:worksFor, ACME Inc. The object is a node (link) or a literal value (a name). | Step 5, without literals |

### D. Good to know: editor support and forms

| Topic | Must-have content | Coverage |
|---|---|---|
| Editor support via `$schema` | Editors such as VS Code read `$schema` and use the schema for key completion, hover help and error marks while you type. The playground editor (Monaco) is the same editor component. | Missing |
| Forms from schemas | Libraries (for example JSON Forms, react-jsonschema-form, JSON Editor) generate an input form from a JSON Schema. The same schema then drives editing, validation and the graph. | Missing |

## Missing content, summary

1. Group A is fully missing (web standards, web document, JSON basics).
2. Instance document and the one-schema-many-instances relation are not explained.
3. What `$schema` does for tools (validation, editor support) is not explained.
4. No example of a validation error. Proposal: an `age` property with `"32"` instead of `32`.
5. Typing is missing, including the difference between JSON Schema `type` and `@type`.
6. "Knowledge graph" and "node" are not defined, triples with literal objects are not shown.
7. Group D is fully missing.
8. No comparison of schema and instance with class and object, no mention of inheritance and composition.

## Open points

- Object orientation: where to place it. Option 1: one sentence in the "Relation instance - schema"
  row of group B (class and object), plus one sentence on inheritance and composition. Option 2: a
  separate item at the end of group B. Option 3: group D, because the playground does not show
  inheritance or composition. Proposal: option 1 for class and object, because it explains the
  relation that steps 1 and 2 build. Inheritance and composition go in one short sentence after it.
- Validation error example: only in the primer text, or also as a real broken instance in the
  playground. A real instance needs an `age` property in the Person schema snippet.

## Notes for the implementation

- `guide.yaml` has only plain-text fields (`click`, `observe`, `tasks`). Step 0 needs a new field, for
  example `sections: [{title, items}]`, that the guide panel renders as `<details>` blocks.
- `next_key()` in `src/oold_playground/core/guide.py` shows the first step that is not completed. Step 0
  has no state to complete, so it needs its own rule, for example "shown at start until skipped or step 1
  is done", and it must stay reachable with `<`.
- The heading "Step N of 6" must not count step 0 as a step.
- Each primer item can name the step where the term appears ("see step 3") to connect primer and walkthrough.
