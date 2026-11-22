# Improvement Round 1

Based on a walk through the tested build (tag `v0.5-tested`) at 1600x1000 px, from the point of
view of a demo day visitor who clicks while the author explains.

| # | Problem | Change | Status |
|---|---|---|---|
| 1 | Nothing tells the visitor which step comes next or what it shows. | Add a guide panel at the top: current step number, one sentence on what to click, one sentence on what to observe. The button of the next step gets a visible highlight. After step 4 the guide points to "Add more ..." and the graph edits. | done: guide panel (src/oold_playground/ui/guide_panel.py, texts in data/guide.yaml), highlight class pl-next, check marks |
| 2 | Editors are much taller than their content. Snippet cards 2 and 3 are below the visible area. | Editor height follows the content (minimum about 6 lines, maximum about 18 lines). The Person column fits into 1000 px height up to step 3 without scrolling where possible. | done: editor height 6 to 18 lines; snippet cards 2 and 3 are inside 1600x1000 (E2E test) |
| 3 | The graph uses a small part of its area. | Fit the view after each change, larger nodes and labels, and a graph height that matches the left column. | done: larger text, height estimated from the left column (380 to 640 px). Later changed to a fixed layout without physics and one fit without animation after each change, because the repeated fits moved the graph for about 6 s |
| 4 | Snippet content is shown in a narrow dark box. | Show the snippet text full width in a light code box, with the text color of the block it will create (red, green). | done |
| 5 | "1 edges", no color legend. | Correct singular and plural. Add a small legend under the graph: document colors and edge types. | done |
| 6 | Node label "alice" before step 2 is not explained. | The guide text of step 2 explains that the label changes to "Alice" because the context maps `name` to `schema:name`. | done: part of the guide text of step 2 |

Each change must keep `uv run pytest tests/unit -q` and the E2E suite green.
