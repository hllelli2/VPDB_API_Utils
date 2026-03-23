# VPDB_API_Utils
Scripts and utilities for fetching data from the VEuPathDB API.

## Example script usage

I use uv to run the scripts in this project but you can also run them with python directly, as long as you have the dependencies installed from the pyproject.toml file.

```bash
uv run VPDB_API_Utils/scripts/downloadPDOrganism.py "Trypanosoma brucei brucei TREU927" output.tsv
```

This command will fetch data for the specified organism and save it to `output.tsv`. You can replace the organism name and output file path as needed.

```bash
uv run VPDB_API_Utils/scripts/downloadAllPDsPMID.py PMID_genes.tsv
```
This command will fetch data for all organisms listed in the default input file (`data/organisms_full_082025.csv`) and save the results to `PMID_genes.tsv`. You can specify a different output file path and a custom input file if needed. Ensure it's in the same format as the default one.




### Development setup

Before we start developing, make sure you have the following tools installed:

Prerequisites:
- pipx

pipx is a tool to help you install and run Python applications in isolated environments. It is all we need to install the rest of the development tools.

1. Install pipx if you haven't already. You can find instructions [here](https://pipxproject.github.io/pipx/installation/).

2. Use pipx to install nox, uv (Universal Versioner), and pre-commit:
Note: The `[pbs]` extra for nox includes additional plugins, allowing it to download Python.

```bash
pipx install nox[pbs] uv pre-commit
```

3. Now, we can use nox to set up our development environment. Run the following commands in your terminal:

```bash
 nox -s install 
```

This command will create a virtual environment and install all the development dependencies specified in the `pyproject.toml` file. Populate the pyproject.toml file with your desired dependencies before running this command. *Note: You can run this command multiple times to ensure all dependencies are installed correctly.*

```bash

nox -s chores 
```

This command will run various code quality and formatting tools to ensure your code adheres to best practices.

```bash
 nox -s tests 
```


4. (Optional) (But recommended) Set up pre-commit hooks to automatically run code quality checks before each commit:

```bash
 pre-commit install 
```

This command will install the pre-commit hooks defined in the `.pre-commit-config.yaml` file. This helps maintain code quality by running checks before each commit.

That's it! You now have a fully set up development environment for your Python project. You can start coding, and the tools will help you maintain code quality and consistency. When you want to run Python scripts, please use:

```bash
uv run python ./path/to/myscript.py
```

   



