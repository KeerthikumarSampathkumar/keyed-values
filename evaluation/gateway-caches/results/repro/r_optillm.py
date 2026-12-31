import ast,types
src=open("/tmp/v82/clones/algorithmicsuperintelligence__optillm/optillm/inference.py").read()
node=[n for n in ast.parse(src).body if isinstance(n,ast.ClassDef) and n.name=="PromptCache"][0]
torch=types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: False))  # stub: only used for a timestamp field
ns={"torch":torch}
exec("from collections import OrderedDict, defaultdict\nfrom functools import lru_cache\nfrom typing import Optional\n"+ast.get_source_segment(src,node),ns)
c=ns["PromptCache"]()
pA="Transfer 100 dollars from account A to account B and confirm"
pB="Transfer 100 dollars from account B to account A and confirm"
c.add_to_cache(pA,"REPLY: funds moved A to B",0.2,0.9)
print("caller B (reverse transfer) served:",c.get_cached_response(pB,0.2,0.9))
