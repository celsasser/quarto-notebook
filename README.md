# quarto-notebook

A Quarto extension that gives a set of notebook sites one shared look and behavior: callouts, panels and highlights, tooltips, external links that open in their own tab, and a small build makefile.

It requires Quarto 1.9 or later.

## Install

In the root of a Quarto website:

```sh
quarto add celsasser/quarto-notebook
```

This copies the extension into `_extensions/celsasser/notebook/`. Commit that folder, so the site builds from a plain clone.

Then select the format in `_quarto.yml`:

```yaml
format:
  notebook-html:
    theme:
      - styles/site.scss
```

The format sets shared page defaults, such as the table of contents and full page layout. Any option you set here wins over them.

## Configure

`styles/site.scss` belongs to the site. Override a setting under `scss:defaults`, and add styles that only this site needs under `scss:rules`:

```scss
/*-- scss:defaults --*/
$highlight-color: #d0f9e4;
$sidebar-title-color: #7a2f00;

/*-- scss:rules --*/
```

Every setting and its default is in [`settings.scss`](_extensions/notebook/styles/settings.scss).

## Build

Create a `qbld.mak` in the site's root with one line:

```make
include _extensions/celsasser/notebook/tools/qbld.mak
```

Then run `make -f qbld.mak help` to list the targets. The `links` target needs Python 3.

## Update

```sh
quarto update celsasser/quarto-notebook
```

An update replaces everything under `_extensions/celsasser/notebook/`, so never edit those files in a site.

## Example Site

`example/` shows every style next to the name you type to get it. To build it with the extension as it is in your clone:

```sh
cd example
quarto add .. --no-prompt
make -f qbld.mak site
```

A local install goes to `_extensions/notebook/`, without `celsasser/`. Repeat `quarto add` after each change to the extension.
