# OO-LD Playground: Specification

Version 0.1, 2026-11-19. Sources: [idea.md](idea.md), [Idea.png](Idea.png),
[IDEA_REVIEW.md](IDEA_REVIEW.md) section 6, [feasibility/RESULTS.md](feasibility/RESULTS.md).

## 1. Purpose

The playground explains Object Oriented Linked Data (OO-LD) in small steps. Each step adds one
concept to a document, and a graph shows the effect. The main message: linked data connects
isolated data, and OO-LD gives one document both a structure (JSON Schema) and a meaning
(JSON-LD context).

The author guides visitors at a demo day. The visitors do the clicking. The controls must therefore
be simple and the order of steps must be visible.

## 2. Scope

### In scope (part 1)

- Two entity types: Person and Organisation.
- One instance document and one OO-LD schema per type, shown in editors.
- Building blocks (snippets) that the visitor inserts with a button.
- A graph of entities, schemas and their relations, synchronized with the documents in both
  directions.
- Additional prepared example entities, added by button, shown only in the graph.

### Postponed (part 2, remains in the plan)

- A second schema with other keywords that maps to the same vocabulary, to show interoperability.
- Nodes colored by their RDF type instead of by their document.

### Out of scope

- Saving documents, user accounts, a server backend.
- Drag and drop of snippets.
- Browsers other than Chromium-based browsers (not tested, see section 10).

## 3. Terms

| Term | Meaning |
|---|---|
| Instance document | A YAML or JSON document that describes one entity, for example one person. |
| OO-LD schema | A JSON Schema document that also contains a JSON-LD `@context`. |
| Snippet | A prepared building block of text that a button inserts into a document. |
| Color block | Lines in an editor that keep the color of the snippet they came from. |
| Example entity | A prepared Person or Organisation from a JSON file, shown only in the graph. |

## 4. Layout

The page has two main sections, as in [Idea.png](Idea.png). By default each section has 50 % of the
width. A vertical handle between the sections can be dragged to change the split (each section
keeps at least 480 px if the window allows) and a double click on it resets the split to 50/50.

**Left section: documents and building blocks**

- Top row: step 4 and step 5 controls ("Add a second node", "Link both").
- Column 1 (Person):
  1. Person instance editor.
  2. "Insert schema reference" button (step 1).
  3. Person schema editor.
  4. A gap of twice the height of the "Insert schema reference" button (62 px).
  5. JSON Schema snippet (step 2) with a fixed note on schemas.
  6. JSON-LD context snippet (step 3) with a fixed note on vocabularies. The two snippet cards have
     no space between them.
- Column 2 (Organisation): Organisation instance editor, a gap equal to the gap between the Person
  instance and Person schema editors (51 px), and the Organisation schema editor. Hidden until step 4 is done.

**Right section: graph**

- The panelini GraphDetailTool pane.
- Above it: "Add more Persons" and "Add more Organisations" buttons, with the step number 6 next to
  them.
- The graph height follows the boxes that are expanded (editors and snippet cards), including the
  gaps, between a minimum and a maximum.

Common elements:

- Each editor shows the document title in its header bar. The header bar has the color of the
  document (section 6.4).
- Each editor has a validation line below it (section 7.3).
- Each editor has a switch between YAML and JSON (section 7.1).
- Each step control shows its step number next to it. The step number gets a check mark when the
  step is done.
- A "Reset" button restores the initial state (section 7.5).
- An "Undo" button reverses the last change (section 7.5).

## 5. Initial state

| Element | State |
|---|---|
| Person instance editor | Visible, expanded, contains the first instance document (section 8.1) |
| Person schema editor | Visible, collapsed, contains a schema with `$id`, `title` and `type: object` only |
| Snippets (steps 2 and 3) | Visible, collapsed, each with its step number |
| Organisation editors | Hidden |
| Graph | Shows one node: the Person instance |
| "Add more ..." buttons | Visible, disabled until step 5 is done |
| "Undo" button | Visible, disabled (no history) |

## 6. Steps

The numbers in [Idea.png](Idea.png) define the order. A step control stays usable after its step.
Repeating a step does not insert a duplicate (section 7.4).

### 6.1 Step 1: Insert schema reference

- The button inserts `$schema: <Person schema IRI>` into the Person instance document.
- The inserted line is a blue color block.
- The Person schema editor expands.
- The graph adds the Person schema node and a `HasSchema` edge from the Person node to it.

### 6.2 Step 2: JSON Schema snippet

- The visitor expands the green snippet and clicks "Insert snippet to schema". The snippet card collapses
  again (also when the snippet is present already). Undo expands it again.
- The JSON Schema part (`properties`, `required`) is inserted into the Person schema. It is a green
  color block.
- From now on the validation line of the Person instance checks the instance against this schema.

### 6.3 Step 3: JSON-LD context snippet

- The visitor expands the red snippet and clicks "Insert snippet to schema". The snippet card collapses
  again (also when the snippet is present already). Undo expands it again.
- The `@context` block is inserted into the Person schema. It is a red color block.
- The context maps the properties of the Person instance to vocabulary IRIs, for example `name` to
  `schema:name`.
- The graph shows the mapped literal properties in the node details (section 9.3).

### 6.4 Step 4: Second node

"Add a second node":

- The Organisation instance editor and the Organisation schema editor appear. Both contain complete
  prepared documents (section 8.2).
- The graph adds the Organisation node, the Organisation schema node, and the `HasSchema` edge
  between them.

### 6.4a Step 5: Link both

"Link both" (enabled after "Add a second node"):

- Inserts the `works_for` property into the Person schema: a JSON Schema property and a context
  mapping to `schema:worksFor` with `"@type": "@id"`.
- Inserts `works_for: <Organisation IRI>` into the Person instance.
- The graph adds the edge `schema:worksFor` from the Person node to the Organisation node.

The Organisation schema that "Add a second node" shows has the same color code as the Person
schema: the `@context` part is a red color block and the schema part (`required` and `properties`) is
a green color block. `title` and `type` have no color block. The document text is unchanged.

The inserted parts are color blocks in the colors of their building blocks: blue for the
reference value, red for the context mapping, green for the schema property.

### 6.5 Additional example entities

- "Add more Persons" adds the next prepared Person example to the graph. Each new example Person
  works for the example Organisation that was added last (order of addition, not the number). When
  there is none, or all were deleted, it works for the Organisation instance (ACME Inc.). The graph
  shows a `schema:worksFor` edge for it.
- "Add more Organisations" adds the next prepared Organisation example to the graph. It stays
  disabled until at least one example Person exists (and step 5 is done).
- Each button adds up to five examples. After that, the button is disabled.
- Both buttons are step 6 of the walkthrough. Step 6 has three sub-tasks in this order: add at least
  one more Person, add one more Organisation, add at least one more Person (it becomes an Employee).
  The guide shows them as a checklist with a check mark for each finished sub-task, and the
  highlight follows the next open sub-task. Step 6 is done when the added examples include a Person
  with the Person schema, an Organisation and a Person with the Employee schema (derived from the
  documents, so Undo removes the completion). The guide then shows the final text: "All 6 steps are
  done, now explore" with a list on the Person and Employee schemas, the node details and the
  FOAF mapping. The guide texts of steps 4 and 5 explain ids as web addresses and links as triples.
- The guide card has two small buttons, "<" and ">", in its top right corner. They show the card of
  the previous or next step in walkthrough order, and the final card after step 6. They are
  disabled at the ends and work before and after all steps are done. Browsing changes neither the
  state, the step badges nor the highlight of the next control. Each new state shows the card of
  the current step again. A browsed card of step 6 shows its checklist with the real check state.
- A click on either button collapses the four document boxes (Person instance, Person schema,
  Organisation instance, Organisation schema). Undo restores them.
- Example entities get no editor. Their documents exist in memory. Edits in the graph change these
  documents (section 9.4).

### Document colors

| Document | Color |
|---|---|
| Person instance and Person nodes | Yellow |
| Person schema | Blue |
| Organisation instance and Organisation nodes | Purple |
| Organisation schema | Orange |
| Schema reference block | Blue |
| JSON-LD context block | Red |
| JSON Schema block | Green |

## 7. Editors

### 7.1 Format

- The editors show YAML by default.
- The YAML/JSON switch converts the current document and shows it in the other format.
- The switch works only when the document is syntactically valid. Otherwise the switch is
  disabled and the validation line shows the syntax error.
- Switching the format removes the color blocks of that editor, because the line positions change.

### 7.2 Keyboard editing

- The visitor can edit all editors with the keyboard at any time.
- Typed text has the default editor color.
- An edit that touches a color block removes the color of that block only. Other color blocks keep
  their color and move with the text.

### 7.3 Validation line

The line below each editor shows one of these results:

- `✅ Valid`
- `❌ Syntax error, line <n>: <message>`
- `❌ Schema error, line <n> (<path>): <message>`
- `ℹ️ No schema referenced` (instance without `$schema`)

The line number refers to the editor content. For schema errors, the playground finds the line of
the property path in the document. The validation line shows the first error.

### 7.4 Snippet insertion

- Insertion works on the parsed document, not at the cursor position. The playground parses the
  document, adds the snippet content at its defined place, and writes the document back.
- The insert button is disabled while the target document has a syntax error. The validation line
  gives the reason.
- If the content already exists in the document, the button changes no text. It only collapses
  the snippet card, and Undo expands it again.
- After insertion, the inserted lines become a color block.

### 7.5 Undo and Reset

The playground state consists of all documents, their color blocks, the visible editors, the
completed steps, and the added example entities.

**Undo**

- The playground stores a copy of the state before each change. A change is one of:
  - a step button or a "Insert snippet to schema" button,
  - an "Add more ..." button,
  - a graph action (section 9.4),
  - a YAML/JSON switch,
  - a keyboard edit. Typed text counts as one change when the editor sends it to Python, that is
    after a short pause in typing.
- "Undo" restores the state before the last change, including the color blocks and the visible
  editors. The graph follows the restored documents.
- Repeated clicks undo further changes, up to 50 changes back.
- "Undo" is disabled when the history is empty.
- There is no "Redo".
- Monaco's own Ctrl+Z inside an editor keeps working. It only affects the text of that editor.

**Reset**

- "Reset" restores the initial state (section 5) and clears the undo history.

## 8. Example data

### 8.1 Person

First instance document (initial state):

```yaml
id: https://example.org/person/alice
name: Alice
email: alice@example.org
```

IRI of the Person schema: `https://example.org/schema/Person`.

### 8.2 Organisation

Organisation instance document:

```yaml
$schema: https://example.org/schema/Organisation
id: https://example.org/org/acme
name: ACME Inc.
```

The Organisation schema is complete from the start: `@context`, `properties` and `required`.

### 8.3 Example files

- `examples/persons.json`: up to five Person documents, with variation in the properties.
- `examples/organisations.json`: up to five Organisation documents.
- The vocabulary is schema.org (`https://schema.org/`).
- All IRIs use the `https://example.org/` namespace. The playground never resolves them over the
  network.

## 9. Graph

### 9.1 Graph source

- The playground builds the graph from the expanded JSON-LD of all documents.
- For each instance, the playground resolves the `@context` of the referenced schema through an
  in-memory document loader.
- The playground rebuilds the graph after each valid change of a document.

### 9.2 Nodes

- One node for each instance document. One document describes one entity.
- One node for each schema that an instance references (Person, Organisation and Employee).
- Node label: the value mapped to `schema:name`. If there is none, the last part of the `id`.
- Node color: the document color (section 6.4).

### 9.3 Edges

- `HasSchema`: from an instance node to the node of its schema.
- The legend under the graph lists only the document colors (Person instance, Person schema,
  Organisation instance, Organisation schema, Employee schema) and edge types (`HasSchema`,
  property link) that occur in the current graph. It grows with the steps, for example the
  Organisation entries appear in step 4 and the Employee schema entry after an Employee exists.
- One edge for each property that the context maps to an IRI and whose value is the IRI of
  another entity in the graph. Edge label: the compact IRI, for example `schema:worksFor`.
- The Employee schema maps `employed_at` to `foaf:member` with `@reverse` (primary mapping) and
  lists `schema:worksFor` as synonym in `x-oold-context`. Its `x-oold-sssom` block gives
  `predicate_id: skos:closeMatch`, because `foaf:member` and `schema:worksFor` point in opposite
  directions. An Employee that works for an Organisation gives two edges: `foaf:member` from the
  Organisation to the Employee and `schema:worksFor` from the Employee to the Organisation. Both
  belong to the property `employed_at`.
- The JSON-LD expansion adds only exactMatch synonyms (OO-LD default). The graph also requests
  closeMatch synonyms: it draws their edges solid like other edges, marks them with `"match": "closeMatch"`, and
  takes the target from the value of the term. broadMatch, narrowMatch and relatedMatch synonyms
  give no edges. Further `x-oold-context` mappings: `full_name` as `schema:name` (exactMatch) is used for
  the expansion, so that `schema:name` gives the node label. `email` as `schema:email` is a
  closeMatch synonym of a literal and gives no edge.
- Properties with literal values (for example `schema:name`) are not edges. The node details show
  them.
- Properties that the context does not map do not appear in the graph.

### 9.4 Synchronization from the graph to the documents

The graph and the documents update each other in both directions.

The graph has no drawing mode. Graph edits use a detail form with a select for each link
property and a right-click menu. A "Schema editor" card next to the detail form edits the schema
documents (it replaces the earlier "Add link" form, see feasibility/RESULTS.md Test 4 for the
history). The detail form and the Schema editor share the width 1:2.

| Action in the graph | Control | Effect on the document |
|---|---|---|
| Change a value in the node details | Detail form after a click on a node | The property in the instance document changes |
| Rename a node | `name` field in the detail form | The property mapped to `schema:name` changes |
| Set or change a link | Select of the link property in the node details (options: "(none)" and the other entity nodes), then "Apply" | The IRI of the target is set in the source document. "(none)" removes the property |
| Delete a link | Right-click on the edge, "Delete link" | The property is removed from the source document |
| Delete an example entity node | Right-click on the node, "Delete" | The example document is removed |

- The playground rejects a graph action that would make a document invalid against its schema. The
  graph returns to the previous state and shows the reason.
- Schema nodes and `HasSchema` edges cannot be edited in the graph. A click on a schema node
  shows the text "Schema nodes can be edited in the schema editor on the right." and binds the
  "Schema editor" card to that schema document. The card has the format switch and the
  validation line of the left boxes and shows no color blocks. An edit in it keeps the color
  blocks of the left box and moves them with the text. A click on an instance node shows
  "Instance nodes can only be edited through the form editor to the left." in the card, with no
  editor. With no node selected the card shows "Select a node in the graph.".
- A term with `@type: @id` is a link property (a select in the node details) unless its property
  in the schema has a `format` keyword. The Employee schema gives `email` `format: iri` and the
  Organisation schema gives `url` `format: uri`. Both are text fields when they have a value, and
  have no select when the document lacks them.
- The select of a link property offers "(none)" and the entity nodes that the `x-oold-range` keyword
  of the schema property allows. `x-oold-range: <schema IRI>` is a shorthand for
  `{"allOf": [{"x-oold-ref": "<schema IRI>"}]}`, which is read too, and an `anyOf` list of
  `x-oold-ref` items allows any of its IRIs. An entity is offered when the `$schema` of its document
  is one of these IRIs. Other shapes, such as an `allOf` with several refs, give no restriction,
  because the exact `$schema` cannot show that a document matches all of them. Without the keyword every entity is offered. A
  current value outside the range stays in the list and stays selected. The `link_schema` snippet
  and the Employee schema give `works_for` and `employed_at` the range
  `https://example.org/schema/Organisation`.
- Node details label each field with the `title` of the property in the schema of the node, or
  with the document key when there is none (no compact IRI in the label).
- Graph changes to the editor documents do not create color blocks.

## 10. Technical base

Verified in [feasibility/RESULTS.md](feasibility/RESULTS.md):

- Python app with Panel and panelini, running in the browser with Pyodide.
- `DecoratedMonacoEditor`: subclass of the panelini `MonacoEditor` with a patched JavaScript bundle
  that supports color blocks (package `playground-widgets`).
- panelini `GraphDetailTool` for the graph.
- `pyyaml` for YAML, `jsonschema` for validation, `pyld` for JSON-LD expansion.

Deployment:

| Target | Method |
|---|---|
| Local, without internet | `panel convert --to pyodide-worker`, then `bundle_offline.py`. Served from `localhost` by any static web server. A service worker serves the CDN files from a local copy. |
| Online | The same build, hosted on GitHub Pages. The local copy of the CDN files is optional. |

Constraints:

- The service worker needs `http://localhost` or HTTPS. Opening the files directly (`file://`) is
  not supported.
- Tested only in Chromium.
- The local bundle is about 115 MB before size reduction.

## 11. Acceptance criteria

Each criterion names a check that can fail.

1. After loading, the page shows the Person instance editor (expanded), the Person schema editor
   (collapsed), both snippets (collapsed, with step numbers), and a graph with exactly one node.
2. Step 1 adds a `$schema` line in blue, expands the schema editor, and the graph shows two nodes
   and one `HasSchema` edge.
3. Step 3 inserts an `@context` block in red into the Person schema. The node details of the Person
   node show `schema:name` with the value `Alice`.
4. Step 2 inserts a green block. Changing `name: Alice` to `name: 42` shows a schema error with
   the line number of `name`.
5. Step 4 "Add a second node" shows the Organisation editors. The graph shows four nodes and two
   `HasSchema` edges.
6. Step 5 "Link both" adds `works_for` to the Person schema and instance. The graph shows a
   `schema:worksFor` edge from Alice to ACME.
7. Typing inside one color block removes the color of that block only. A new line above another
   block moves that block with the text.
8. Each step button, clicked a second time, does not change the document.
9. "Add more Persons" adds one node per click with a `schema:worksFor` edge to the newest added
   Organisation (ACME without one), collapses the four document boxes, and is disabled after five
   clicks. The same applies to "Add more Organisations" without the edge. Step 6 is completed after a
   Person, an Organisation and an Employee were added (in this order).
10. Changing the name of a node in the graph changes the `name` line in the matching editor.
    Changing `name` in an editor changes the node label.
11. Deleting the `schema:worksFor` edge in the graph removes `works_for` from the Person instance.
12. The YAML/JSON switch shows the same document in JSON and back in YAML without data loss.
13. After steps 1 to 5, each click on "Undo" reverses one step in reverse order, including color
    blocks, visible editors and graph. After the last undo the page matches the initial state and
    "Undo" is disabled. "Reset" after any sequence restores the initial state and disables "Undo".
14. With all requests to hosts other than `localhost` blocked, the bundled page loads and passes
    criteria 1 to 6.
15. The same build runs on GitHub Pages.

## 12. Decisions on assumptions

The author confirmed these points on 2026-11-19. They are part of the spec above.

1. A "Reset" button restores the initial state.
2. The "Add more ..." buttons stay disabled until step 5 is done. "Add more Organisations" also
   stays disabled until an example Person exists.
3. The parts that "Link both" inserts are colored by their building block.
4. The YAML/JSON switch removes the color blocks of that editor.
5. The graph rejects actions that make a document invalid. In addition, an "Undo" button reverses
   mistakes (section 7.5).
6. Schema nodes and `HasSchema` edges cannot be edited in the graph. Schema documents are edited
   in the "Schema editor" card.
7. The validation line shows only the first error.
