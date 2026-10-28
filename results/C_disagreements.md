# C5: test samples where TF-IDF and CodeBERT disagree
2 of 1263 test samples disagree. Read each snippet, then write the
one-line reason (what visible code cue each model likely used). Do not run the code.

## ["xLangKode","sub275:3217855"] (xLangKode); true label MALICIOUS
- TF-IDF (char): BENIGN, p(malicious)=0.473
- CodeBERT: MALICIOUS, p(malicious)=1.000
```c
// Persistence
void persist() {
    // Simulate persistence
    printf("Persistence achieved.\n");
}

// Main function
int main() {
    // Persist
    persist();
    return 0;
}
```
Reason 1: Clean printf/main style looks like CodeNet to TF-IDF; CodeBERT likely keyed on the word "persistence".


## ["Sorel20m","c7f5ece87d784440a215094a0a375f9c7242759fa37ab6d5411c3cffad267274"] (Sorel20m); true label MALICIOUS
- TF-IDF (char): MALICIOUS, p(malicious)=0.895
- CodeBERT: BENIGN, p(malicious)=0.002
```c
int main()
{
  return __main();
}
```
Reason 2: Two-line stub with no behavior; TF-IDF likely used decompiler formatting and __main; malicious label comes only from the Sorel20m source.
