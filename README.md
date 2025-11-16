# MEPA – Interpretador e Depurador

Este projeto implementa um interpretador completo da linguagem MEPA, permitindo carregar, editar e executar programas diretamente em um ambiente interativo. O REPL oferece comandos para manipulação de código linha a linha, enquanto o interpretador executa todas as instruções padrão da linguagem, incluindo operações aritméticas, desvios, rótulos, procedimentos e gerenciamento de memória.

O sistema também inclui um depurador integrado que possibilita acompanhar a execução passo a passo, visualizar o estado da memória e da pilha e observar como cada instrução altera o comportamento do programa.

---

## Estrutura do Projeto

```
MEPA/
├── mepa_program.py       # Carrega e organiza o código-fonte MEPA
├── mepa_interpreter.py   # Interpretador principal (pilha, memória, PC, exec)
├── mepa_debugger.py      # Depurador com NEXT, STACK e fluxo inteligente
├── mepa_repl.py          # Interface REPL (LOAD, LIST, INS, DEL, SAVE...)
├── utils.py              # Funções auxiliares (confirm dialogs, etc.)
├── MEPA.py               # Main
└── exemplo_sucesso.txt   # Exemplo de código MEPA
```

---

## Como usar o REPL

Execute o interpretador:

```bash
python MEPA.py
```

Você verá o prompt:

```
>
```

A partir daí pode usar os comandos principais:

### **LOAD <arquivo>**

Carrega um arquivo MEPA.

```
> LOAD exemplo_sucesso.txt
```

### **LIST**

Lista o código carregado, paginado.

### **INS <linha> <instrução>**

Insere ou substitui uma linha.

```
> INS 30 CRCT 10
```

### **DEL <linha>**

Remove linhas do código.

### **SAVE [arquivo]**

Salva o programa.

### **RUN**

Executa o programa MEPA completamente.

### **EXIT**

Sai do REPL.

---

## Modo de Depuração (DEBUG)

Ative com:

```
> DEBUG
```

Mostra a primeira linha sem executar e oferece os comandos:

### **NEXT**

* Exibe a linha atual se ainda não foi mostrada
* Caso já mostrada, executa e mostra a próxima
* Mantém coerência com fluxos tradicionais de depuradores

### **STACK**

* Executa silenciosamente **uma** instrução
* Exibe estado da **memória + pilha**
* Reconfigura o fluxo para o próximo NEXT se comportar como esperado

### **STOP**

Sai do modo debug.

---

## Como o interpretador funciona

O interpretador MEPA implementa:

* **PC (program counter)**
* **Pilha de dados**
* **Memória estática (vetor de variáveis)**
* **Mapa de rótulos → linhas**
* **Execução instrução a instrução**

Principais instruções suportadas:

* INPP, AMEM, DMEM, PARA, CRCT, CRVL, ARMZ, INVR, CONJ, DISJ
* SOMA, SUBT, MULT, DIVI
* CMME, CMMA, CMIG, CMDG, CMEG, CMAG
* DSVS, DSVF
* NADA
* IMPR
---

## Exemplo de Programa MEPA

```
10 INPP
20 AMEM 3
30 CRCT 5
40 ARMZ 1
50 CRCT 1
60 ARMZ 0
70 CRCT 2
80 ARMZ 2
90 L1: NADA
100 CRVL 2
110 CRVL 1
120 CMEG
130 DSVF L2
140 CRVL 0
150 CRVL 2
160 MULT
170 ARMZ 0
180 CRVL 2
190 CRCT 1
200 SOMA
210 ARMZ 2
220 DSVS L1
230 L2: NADA
240 CRVL 0
250 IMPR
260 DMEM 3
270 PARA
```

---

## Requisitos

* Python 3.10+

Nenhuma biblioteca externa é necessária.

---
