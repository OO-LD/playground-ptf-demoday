# Playground Idea

Very digestable step by step extension of concepts with small bites. Alot of visual representation - Graph with nodes and edges to viszualize interoperability and breaking the isolation of data silos. 

## Requirements
- Must run locally without internet access once developed
- Must be hostable online, preferably as a GitHub page
- Ideally runable in pyodide

## Technical base
- panelini 
	- JSON/YAML editor panes
	- Visual elements with code snippets - colored boxes
	- GraphDetailTool (displaying nodes and making them editable)

## Step by step addition of components of OO-LD

- Plain JSON / yaml
	- First instance document example: Person with "name" and "id", adding "works for" 
	- Schema document with @context acting as remote context
	- adding remote context reference via $schema to the instance document
	- Second instance example: organisation 

- Playground offering building blocks
	- Schema part
	- LD-context part
	- Additional properties (through buttons)
- Playgroud yaml editor stay fully active
	- allow editiing with keyboard (default font and color of newly entered text)
	- have schema validation and syntax checking

- Adding more exemplary nodes per button click lets the graph grow, but doesnt add additional editor panes

Second part / later on:
- New Schema with other keywords but mapping to the same vocabulary --> growing graph (color nodes)
- Demonstrates interoperability

- We would need two main sections
	- JSON/yaml document and building blocks dispaly
		- OO-LD instance document: JSON on top, with a line below that shows the validation and syntax check result
		- OO-LD schema: JSON Schema combined with JSON-LD on bottom
		- Building blocks to drag and drop or copy and paste (expandable/collapsible blocks with different color that offer a copy & insert button)
	- Panelini GraphDetailTool pane that 

## SKetch / Draft provided via file
- first draft in @./idea.png
