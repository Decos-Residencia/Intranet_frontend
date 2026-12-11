# Contrato: mensagens de validação dos formulários (D-011)

`Lib.validarFormulario(form)` → `null` (válido) ou `{ campo, mensagem }` para o primeiro campo inválido, na ordem do formulário. O campo recebe foco e `aria-invalid="true"`; a mensagem vai para o toast.

`<Rótulo>` = texto do `<label for>` do campo, com a primeira letra maiúscula e o resto minúsculo (ex.: "DESCRIÇÃO" → "Descrição").

| Regra violada | Mensagem |
|---|---|
| `required` vazio (só espaços conta como vazio) | `Preencha o campo <Rótulo>.` |
| `minlength=N` | `<Rótulo> precisa de pelo menos N caracteres.` |
| `maxlength=N` | `<Rótulo> pode ter no máximo N caracteres.` |
| `pattern` | `<Rótulo>: ` + `title` do campo (ex.: "Só números, de 3 a 6 dígitos") ou `formato inválido.` |
| `type=email` | `Informe um e-mail válido em <Rótulo>.` |

O servidor continua sendo a autoridade: as mesmas regras existem lá; o front só antecipa.
