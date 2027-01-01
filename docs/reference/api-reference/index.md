---
title: API Reference
---

The Python code of Shiryu, generated from its docstrings. Read it to change or extend Shiryu. To use
Shiryu in a project, see [Dagger commands](../commands.md) instead.

## Package layout

| Package                                   | Contains                                      |
|-------------------------------------------|-----------------------------------------------|
| [`shiryu.main`](shiryu/main.md)           | The `Shiryu` class, the entry point of Dagger |
| [`shiryu.client`](shiryu/client/index.md) | The commands, organized in modules            |
| [`shiryu.base`](shiryu/base/index.md)     | The shared base classes and utilities         |

## Modules

Each folder in `shiryu.client.modules` is one module, such as the linter or the releaser. Shiryu
finds them automatically: it imports every `module.py` file there and registers the class that its
`sdk_module` variable names.
