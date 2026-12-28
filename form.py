
name: Old Form Analysis (disabled)

on:
  workflow_dispatch:

jobs:
  disabled:
    runs-on: ubuntu-latest
    steps:
      - name: Disabled
        run: echo "This old workflow is disabled. Use NHL KHL Form Analysis."
