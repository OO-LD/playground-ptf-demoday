# Review: OO-LD Playground Idea

Review of [idea.md](idea.md) and [Idea.png](Idea.png), written 2026-11-19.

## 1. Strengths

- The steps are small and each step adds exactly one concept: instance, schema reference, context,
  schema, second entity, link. A learner can see the effect of each concept separately.
- The graph shows the main benefit of linked data directly: an edge appears only after the context
  gives the property a meaning.
- The colors connect the views. A snippet, its text in the editor and its node share one color.
- Part 2 (a second schema with different keywords that maps to the same vocabulary) demonstrates
  interoperability, which is the strongest argument for OO-LD.
- Pyodide plus GitHub Pages fits both requirements: no server and a static website.

## 2. Risks and technical points

### 2.1 Offline operation with Pyodide (high priority)

- Panel apps converted with `panel convert` load Pyodide, Bokeh and Panel from a CDN by default.
  For offline operation the build must include Pyodide, all wheels and all JavaScript files
  locally. This adds tens of MB to the site. I have not measured the exact size.
- It is not verified that `panelini` and the GraphDetailTool run in Pyodide. Every dependency must be
  pure Python or available as a Pyodide package. Recommendation: test this first, before writing
  the spec, with a minimal page that shows one GraphDetailTool graph in Pyodide.
- Python libraries for the logic: `pyyaml` and `jsonschema` are available in Pyodide. `pyld` is pure
  Python and should work, but it is not verified.

### 2.2 Colored text sections in the editor (high priority)

The sketch colors text by origin: text inserted from the red snippet stays red, typed text uses the
default color. This is hard to keep correct. When the user edits inside or next to an inserted
block, the editor must move or split the colored ranges after every keystroke.

Recommendation: color by meaning, not by origin. After each change, parse the YAML and color each
section by its key: `$schema` blue, `@context` red, schema keywords (`type`, `properties`,
`required`) green, other content default. The result looks the same for the learner, and the colors
stay correct after manual edits. This needs an editor with text markers (for example Ace, which
Panel's `CodeEditor` uses, or CodeMirror). It is not verified that panelini's editor panes support
markers.

### 2.3 Building the graph from expanded JSON-LD (medium priority)

If the graph is built from the raw YAML keys, part 2 does not work: two schemas with different keys
produce different, unconnected properties. If the graph is built from the expanded JSON-LD (full
IRIs), two different keys that map to the same IRI produce the same edge type automatically.
Recommendation: build the graph from the expanded JSON-LD from the start, so part 2 needs no new
logic.

### 2.4 Context resolution without internet (medium priority)

The instance references the schema via `$schema`, and the schema contains the `@context`. The
JSON-LD processor must resolve these references. Without internet, a custom document loader must
map each IRI to the current text of the matching editor. The IRIs should therefore be fixed example
IRIs, for example `https://example.org/schema/Person`.

### 2.5 Insertion of snippets (medium priority)

- Drag and drop into a text editor is complex and error-prone. Recommendation: only use the
  "Copy & insert" button.
- Insert into the parsed YAML structure and re-serialize, not at the cursor position. Then the
  inserted part is always in the correct place.
- Define the behaviour when the editor contains invalid YAML: disable the button and show the reason
  in the validation line.

## 3. Open questions

1. **Graph nodes:** the sketch mixes document nodes (instance, schema) and entity nodes (the
   organisation). Should one instance document always be one node, or can a document contain several
   entities?
2. **Edge types:** `HasSchema` is an edge between documents. `works_for` is an edge between entities.
   Should the graph show both edge types with different styles, and can the learner hide one type?
3. **Initial state:** which editors are visible at the start? The sketch shows the schema editor
   below the instance editor, but step 1 ("Insert schema reference") suggests that the schema node
   appears only after this step. Is the schema editor empty at the start, or prefilled?
4. **Order of steps:** the sketch adds the context (step 2) before the JSON Schema (step 3).
   idea.md lists the second instance before the building blocks. Which order is correct?
5. **YAML or JSON:** idea.md says "JSON on top", the sketch says "yaml code". Show only YAML, only
   JSON, or a switch?
6. **Generated nodes:** "Add more Persons" adds nodes without editor panes. Where does their data
   come from (fixed examples or generated), and can the learner edit them in the GraphDetailTool?
   Do edits in the GraphDetailTool write back to any document?
7. **Validation line:** should it show only the first error or all errors, and should it point to a
   line in the editor?
8. **Part 2 scope:** is part 2 a requirement for the demo day, or an extension after the demo day?
9. **Use case:** is the playground for a live presentation by you, for visitors who use it alone, or
   both? A live presentation needs a reset button and a fixed sequence. Self-guided use needs short
   explanation texts for each step.

## 4. Smaller points

- The "uncollapsible note on Vocabulary/Schema" boxes in the sketch are a good place for the
  explanation texts. Keep each one to two or three sentences.
- A "Reset" button and a "Next step" indicator help both in a presentation and in self-guided use.
- The `HasSchemaPart` arrow between schema editor and snippets is not a graph edge. Clarify whether
  it should appear in the graph.

## 5. Recommended next action

Answer the open questions in section 3. In parallel, test the Pyodide compatibility of `panelini`
and the GraphDetailTool (section 2.1), because the choice of the technical base depends on the result.

## 6. Decisions (2026-11-19)

The author answered the review. These decisions apply to the spec.

### Technical points (section 2)

| Point | Decision |
|---|---|
| 2.1 Offline operation | Run the Pyodide feasibility test before the spec. Bundling all files locally is acceptable for the first iteration (local deployment). A later online deployment loads the files from the internet and does not need the bundle. |
| 2.2 Colored text | Keep coloring by origin. An inserted snippet keeps the color of its building block. When the user edits inside an inserted block, only that block returns to the default text color. Other inserted blocks keep their color. Implementation: one editor text marker per inserted block, removed when an edit touches its range. |
| 2.3 Graph source | Build the graph from the expanded JSON-LD. |
| 2.4 Context resolution | Not discussed. Keep the recommendation: a custom document loader maps fixed example IRIs to the editor contents. |
| 2.5 Snippet insertion | Button only ("Copy & insert"), no drag and drop. Insert into the parsed document structure, not at the cursor position. |

### Open questions (section 3)

| # | Question | Decision |
|---|---|---|
| 1 | Graph nodes | One document describes one entity. One node stands for one entity and its document. |
| 2 | Edge types | The graph shows the semantic properties that the JSON-LD context maps to IRIs. |
| 3 | Initial state | The instance editor is visible and expanded. The schema editor is collapsed. The snippets are visible and collapsed, each with its step number. The GraphDetailTool pane is visible and shows only the node of the first instance document. |
| 4 | Order of steps | The numbers in [Idea.png](Idea.png) define the order: 1 insert schema reference, 2 JSON-LD context snippet, 3 JSON Schema snippet, 4 add second node and link both. |
| 5 | YAML or JSON | YAML by default, with a switch to JSON per editor. |
| 6 | Generated nodes | Up to five prepared examples per type (Person, Organisation), with some variation, stored as JSON files. |
| 7 | Validation line | A short description of the affected line and the error message. |
| 8 | Part 2 scope | Postponed. Part 2 (interoperability) remains part of the overall plan. |
| 9 | Use case | The author guides visitors, and the visitors click. The controls must be simple. |

### Still open

- The `HasSchema` edge in the sketch connects an instance to its schema. Decision 2 lists only
  context-mapped properties as edges. The spec assumes that `HasSchema` edges are also shown,
  because the sketch shows them and step 1 depends on them. The author should confirm this.
- Decided 2026-11-19: synchronization is bidirectional. Edits in the GraphDetailTool update the
  documents, and edits in the documents update the graph.
- Decided 2026-11-19: a small patch to the panelini `MonacoEditor` component is acceptable, to
  support the colored snippet blocks.
