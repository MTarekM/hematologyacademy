"""Report-only metrics: answer-letter patterns and paraphrase-duplicate options."""
import re, json, itertools

STOP = set("""a an the of in on at to for from with by is are was were be been being and or but not no
as that this these those it its their his her he she they them we you your i which who whom whose
than then so such can could may might must should would will does do did has have had into over under
about after before during more most less least very same other another both each any all some only also
if because while when where what how there here one two""".split())

def letters(items):
    out = []
    for it in items:
        o = it.get('options') or []
        a = it.get('answer')
        if isinstance(a, int) and 0 <= a < min(len(o), 26):
            out.append(chr(65 + a))
    return out

def longest_cycle2(seq):
    """Longest run following a repeated two-letter cycle (period 2). Returns (length, bigram)."""
    best = (0, '')
    for i in range(2, len(seq)):
        if seq[i] == seq[i-2]:
            run = 2; j = i
            while j >= 2 and seq[j] == seq[j-2]:
                run += 1; j -= 1
            if run > best[0]:
                best = (run, seq[j] + seq[j+1])
    return best

def longest_alternating(seq):
    """Longest run of two distinct letters alternating (ABAB...). Returns (length, bigram)."""
    best = (0, '')
    for i in range(2, len(seq)):
        if seq[i] == seq[i-2] and seq[i] != seq[i-1]:
            run = 2; j = i
            while j >= 2 and seq[j] == seq[j-2] and seq[j] != seq[j-1]:
                run += 1; j -= 1
            if run > best[0]:
                best = (run, seq[j] + seq[j+1])
    return best

def longest_same_stride(seq, maxstride=3):
    best = (0, 0, '')
    for s in range(1, maxstride+1):
        run = 0
        for i in range(len(seq)):
            if i >= s and seq[i] == seq[i-s]:
                run += 1
            else:
                run = 1
            if run > best[0]:
                best = (run, s, seq[i])
    return best

def norm_words(t):
    t = re.sub(r"[^a-z0-9 ]+", " ", (t or "").lower())
    return [w for w in t.split() if w not in STOP and len(w) > 2]

def jac(a, b):
    A, B = set(a), set(b)
    return len(A & B) / len(A | B) if A | B else 0.0

def paraphrase_pairs(item, thr=0.50):
    opts = item.get('options') or []
    words = [norm_words(o) for o in opts]
    ans = item.get('answer')
    out = []
    for i, j in itertools.combinations(range(len(opts)), 2):
        if not words[i] or not words[j]:
            continue
        if re.sub(r'\W+', '', (opts[i] or '').lower()) == re.sub(r'\W+', '', (opts[j] or '').lower()):
            continue  # identical text: dupkey's class
        jj = jac(words[i], words[j])
        if jj >= thr:
            out.append((i+1, j+1, round(jj, 2), ans in (i, j)))
    return out


QUANT = re.compile(r"\b(most|mostly|usual|usually|always|never|all|typically|typical|rarely|only|commonest|most common)\b", re.I)

def runs_cycle2(seq, minlen=4):
    """All period-2 runs of length >= minlen: (start_index, length, bigram)."""
    out=[]; i=0; n=len(seq)
    while i < n-1:
        j=i+2
        while j < n and seq[j]==seq[j-2]:
            j+=1
        L=j-i
        if L>=minlen and seq[i]!=seq[i+1]:
            out.append((i,L,seq[i]+seq[i+1]))
        i = j-1 if L>=minlen else i+1
    return out

def paraphrase_flag(item):
    opts=item.get('options') or []
    words=[norm_words(o) for o in opts]
    ans=item.get('answer'); hits=[]
    flat=lambda t: re.sub(r'\W+','',(t or '').lower())
    for i,j in itertools.combinations(range(len(opts)),2):
        if not words[i] or not words[j]: continue
        if flat(opts[i])==flat(opts[j]): continue
        A,B=set(words[i]),set(words[j]); shared=A&B
        contain=len(shared)/min(len(A),len(B))
        qa=bool(QUANT.search(opts[i])); qb=bool(QUANT.search(opts[j]))
        if contain>=0.5 or (len(shared)>=2 and qa and qb):
            hits.append({'pair':[i+1,j+1],'shared':sorted(shared),'contain':round(contain,2),'quant':[qa,qb],'key_in_pair':ans in (i,j)})
    return hits


def doc_freq(items):
    """Fraction of options in the chapter that contain each content word."""
    from collections import Counter
    df=Counter(); n=0
    for it in items:
        for o in (it.get('options') or []):
            n+=1
            for w in set(norm_words(o)): df[w]+=1
    return {w:c/max(n,1) for w,c in df.items()}

def paraphrase_flag2(item, df, rare=0.05):
    """Same-claim paraphrase: >=2 shared rare content words, or 1 rare word with high containment."""
    opts=item.get('options') or []
    words=[norm_words(o) for o in opts]
    ans=item.get('answer'); hits=[]
    flat=lambda t: re.sub(r'\W+','',(t or '').lower())
    for i,j in itertools.combinations(range(len(opts)),2):
        A,B=set(words[i]),set(words[j])
        if not A or not B or flat(opts[i])==flat(opts[j]): continue
        shared=A&B
        rare_shared=[w for w in shared if df.get(w,1.0)<=rare and len(w)>3]
        contain=len(shared)/min(len(A),len(B))
        if len(rare_shared)>=2 or (len(rare_shared)>=1 and contain>=0.6):
            hits.append({'pair':[i+1,j+1],'rare_shared':sorted(rare_shared),'contain':round(contain,2),
                         'quant':[bool(QUANT.search(opts[i])),bool(QUANT.search(opts[j]))],'key_in_pair':ans in (i,j)})
    return hits
