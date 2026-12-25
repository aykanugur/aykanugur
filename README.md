# Aykan Uğur

I build language models for Turkish. I'm in my fourth year of software engineering at İzmir University of Economics and looking for an internship or a first full-time job.

<picture>
  <source media="(max-width: 600px) and (prefers-color-scheme: dark)" srcset="assets/v3/word-dark-narrow.svg">
  <source media="(max-width: 600px)" srcset="assets/v3/word-light-narrow.svg">
  <source media="(prefers-color-scheme: dark)" srcset="assets/v3/word-dark.svg">
  <img src="assets/v3/word-light.svg" alt="The Turkish word çözebileceğim split into çöz (solve), ebil (can), eceğ (will) and im (I): I will be able to solve it." width="100%">
</picture>

Turkish can put a whole English sentence into one word, and tokenizers trained mostly on English cut words like this badly.

You can reach me on [LinkedIn](https://www.linkedin.com/in/aykanugur/) or by [email](mailto:aykanugur157@gmail.com). My [website](https://www.aykanugur.com) has the longer version, and my models are on [Hugging Face](https://huggingface.co/Aykanugur157).

## Turkish Wiki QA

[My dataset](https://huggingface.co/datasets/Aykanugur157/tr-wiki-qa) now has 388,553 question and answer pairs from Turkish Wikipedia. It is one of the largest Turkish Wikipedia QA sets on Hugging Face and has been on the trending list there. Language models wrote the pairs and screened them, with no human validation. Each answer appears word for word in its passage, and train, validation and test never share an article.

I ran my baselines on the first release, which had 75,391 pairs. A [LoRA adapter for Qwen3.5-2B](https://huggingface.co/Aykanugur157/qwen3.5-2b-tr-wiki-qa-lora) trained on 3,000 rows scored higher on XQuAD-tr than [BERTurk](https://huggingface.co/Aykanugur157/bert-base-turkish-tr-wiki-qa) trained on 67,661. This is from a single run.

| Model | Training rows | Exact match | F1 |
|---|---:|---:|---:|
| Qwen3.5-2B with LoRA | 3,000 | 48.5 | 68.0 |
| BERTurk | 67,661 | 43.1 | 62.3 |

## So far

- B.Sc. Software Engineering, 2022 to 2027. GPA 3.67, top three in my department.
- Software development intern at HAVELSAN in Ankara, summer 2026.
- Student assistant for SE 321.
- ISTQB Certified Tester (Foundation Level) and EPAM A!Tech Bootcamp.
- Software for a VEX robotics team from 2018 to 2020. The team won the Turkish national championship three times.

My model work is in Python with PyTorch, Transformers and PEFT. For applications I mostly use C# with .NET, or TypeScript with React and Next.js.
