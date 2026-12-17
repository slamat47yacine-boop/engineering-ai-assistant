import re
from pathlib import Path
from rich.console import Console
from rich.panel import Panel

console = Console()
OUT_DIR = Path.home() / "ai-system" / "outputs" / "latex"
OUT_DIR.mkdir(parents=True, exist_ok=True)

def safe_name(text: str) -> str:
    return re.sub(r'[^a-zA-Z0-9_-]+', '_', text.strip().lower()).strip('_') or "project"

TEMPLATES = {
    "report": {
        "desc": "Engineering / School Report (ENIT PFE/PFA structure)",
        "code": r"""\documentclass[a4paper,12pt,final]{report}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[english]{babel}
\usepackage{acronym,algorithm,algorithmic,amsfonts,amsmath,amssymb,array}
\usepackage{caption,color,colortbl,enumitem,fancyhdr,float,geometry}
\usepackage{graphicx,hyperref,indentfirst,lmodern,longtable,makecell}
\usepackage{mathrsfs,microtype,siunitx,tikz,titlesec,url}
\usepackage[nottoc]{tocbibind}
\numberwithin{equation}{section}
\pagestyle{fancy}
\fancyhf{}
\cfoot{\thepage}

\title{__TITLE__}
\author{Yacine}
\date{\today}

\begin{document}
\maketitle
\tableofcontents
\listoffigures
\listoftables
\newpage

\chapter*{Abstract}
\addcontentsline{toc}{chapter}{Abstract}
Write your abstract here.

\chapter{Introduction}
Write your introduction here.

\chapter{Methodology}
Describe your methodology and equations here:
\begin{equation}
  V = I \cdot R
\end{equation}

\chapter{Results and Discussion}
Present your simulation and design results here.

\chapter*{Conclusion}
\addcontentsline{toc}{chapter}{Conclusion}
Summarize your main findings here.

\bibliographystyle{IEEEtran}
\bibliography{references}
\end{document}
"""
    },
    "article": {
        "desc": "Research Article (Two-column MJEST / IEEE style)",
        "code": r"""\documentclass[twocolumn,10pt]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{amsmath,amssymb,booktabs,graphicx,hyperref,siunitx,algorithm,algorithmic}
\usepackage[margin=1.8cm]{geometry}

\title{__TITLE__}
\author{Yacine}
\date{\today}

\begin{document}
\maketitle

\begin{abstract}
\textbf{Background:} Introduce the research problem.
\textbf{Objective:} State the aim of the study.
\textbf{Methods:} Summarize materials, methods, and analysis.
\textbf{Results:} Give main quantitative findings.
\textbf{Conclusion:} State the main conclusion.
\end{abstract}

\section{Introduction}
Place the work in context and cite references~\cite{sample2020}.

\section{Related Work}
Compare previous studies critically.

\section{Materials and Methods}
Describe setup, SI units (e.g., \SI{10}{\kilo\watt}, \SI{25}{\celsius}), and equations:
\begin{equation}
  y = a x^2 + b x + c
\end{equation}

\section{Results and Discussion}
Present tables, figures, and discussion.

\section{Conclusion}
Summarize findings and future work.

\bibliographystyle{IEEEtran}
\bibliography{references}
\end{document}
"""
    },
    "poster": {
        "desc": "Academic Poster (A0 Portrait Beamerposter)",
        "code": r"""\documentclass[final]{beamer}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[orientation=portrait,size=a0,scale=1.0]{beamerposter}
\usetheme{gemini}
\usecolortheme{nott}
\usepackage{graphicx,booktabs,tikz,pgfplots,xcolor}
\pgfplotsset{compat=1.14}

\newlength{\sepwidth}
\newlength{\colwidth}
\setlength{\sepwidth}{0.025\paperwidth}
\setlength{\colwidth}{0.45\paperwidth}
\newcommand{\separatorcolumn}{\begin{column}{\sepwidth}\end{column}}

\title{__TITLE__}
\author{Yacine}
\institute{Department of Engineering}

\begin{document}
\begin{frame}[t]
\begin{columns}[t]
\separatorcolumn
\begin{column}{\colwidth}
  \begin{block}{Abstract}
    Summary of your project.
  \end{block}
  \begin{alertblock}{Objectives}
    \begin{itemize}
      \item Objective 1
      \item Objective 2
    \end{itemize}
  \end{alertblock}
  \begin{block}{Methodology}
    Step-by-step methodology.
  \end{block}
\end{column}
\separatorcolumn
\begin{column}{\colwidth}
  \begin{block}{Results and Discussion}
    Key results and figures.
  \end{block}
  \begin{block}{Conclusions}
    Main takeaways.
  \end{block}
  \begin{block}{References}
    \footnotesize{\bibliographystyle{plain}\bibliography{poster}}
  \end{block}
\end{column}
\separatorcolumn
\end{columns}
\end{frame}
\end{document}
"""
    },
    "calendar": {
        "desc": "Rainbow Year Poster Calendar (TikZ A4)",
        "code": r"""\documentclass[a4paper]{article}
\usepackage[margin=0mm]{geometry}
\usepackage{tikz}
\usetikzlibrary{calendar}
\usepackage{xcolor,helvet}
\renewcommand{\familydefault}{\sfdefault}
\pagestyle{empty}

\newcommand{\calyear}{__TITLE__}
\definecolor{m1}{HTML}{F94144}\definecolor{m2}{HTML}{F3722C}
\definecolor{m3}{HTML}{F8961E}\definecolor{m4}{HTML}{F9C74F}
\definecolor{m5}{HTML}{90BE6D}\definecolor{m6}{HTML}{43AA8B}
\definecolor{m7}{HTML}{4D908E}\definecolor{m8}{HTML}{577590}
\definecolor{m9}{HTML}{277DA1}\definecolor{m10}{HTML}{5F4B8B}
\definecolor{m11}{HTML}{9B5DE5}\definecolor{m12}{HTML}{F15BB5}

\begin{document}
\null
\begin{tikzpicture}[remember picture,overlay]
  \node[anchor=north west,xshift=15mm,yshift=-14mm,font=\fontsize{90}{90}\selectfont\bfseries,text=black!85]
        at (current page.north west) {\calyear};
  \node[anchor=north west,xshift=17mm,yshift=-42mm,font=\large\bfseries,text=black!50]
        at (current page.north west)
        {YEAR AT A GLANCE \quad\textbullet\quad PLAN \quad\textbullet\quad DREAM \quad\textbullet\quad DO};
  \begin{scope}[shift={(current page.north west)},xshift=18mm,yshift=-68mm]
  \foreach \mm/\mname/\col [count=\idx from 0] in {%
      01/JANUARY/m1,02/FEBRUARY/m2,03/MARCH/m3,04/APRIL/m4,
      05/MAY/m5,06/JUNE/m6,07/JULY/m7,08/AUGUST/m8,
      09/SEPTEMBER/m9,10/OCTOBER/m10,11/NOVEMBER/m11,12/DECEMBER/m12}{
    \pgfmathsetmacro{\px}{mod(\idx,3)*6.2}
    \pgfmathsetmacro{\py}{-floor(\idx/3)*5.9}
    \begin{scope}[shift={(\px,\py)}]
      \node[anchor=west,font=\bfseries\large,text=\col] at (-0.4,1.05) {\mname};
      \draw[\col,line width=1pt] (-0.4,0.75) -- (5.6,0.75);
      \foreach \dn [count=\jdx from 0] in {M,T,W,T,F,S,S}
        \node[font=\tiny\bfseries,text=\col!70!black] at (\jdx*0.8,0.45) {\dn};
      \calendar[dates=\calyear-\mm-01 to \calyear-\mm-last,week list,
        day xshift=0.8cm,day yshift=0.6cm,
        day code={\node[font=\scriptsize,inner sep=0pt]{\tikzdaytext};}]
        if (Saturday) [text=\col]
        if (Sunday) [text=\col];
    \end{scope}
  }
  \end{scope}
\end{tikzpicture}
\end{document}
"""
    }
}

def generate_latex(template_type: str, title: str):
    key = template_type.strip().lower()
    if key not in TEMPLATES:
        available = ", ".join(TEMPLATES.keys())
        console.print(f"[red]Unknown template '{key}'.[/red] Available: {available}")
        return

    project_dir = OUT_DIR / f"{key}_{safe_name(title)}"
    project_dir.mkdir(parents=True, exist_ok=True)
    main_tex = project_dir / "main.tex"
    content = TEMPLATES[key]["code"].replace("__TITLE__", title.strip())
    main_tex.write_text(content, encoding="utf-8")

    console.print(Panel(
        f"[bold green]Created:[/bold green] {main_tex}\n"
        f"[bold cyan]Template:[/bold cyan] {TEMPLATES[key]['desc']}\n"
        f"[white]Compile later with:[/white] pdflatex main.tex",
        title="LaTeX Project Generated",
        border_style="green"
    ))
