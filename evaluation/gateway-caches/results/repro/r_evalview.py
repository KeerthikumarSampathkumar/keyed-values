import sys, tempfile, os; sys.path.insert(0,"/tmp/v82/clones/hidai25__eval-view")
from evalview.core.judge_cache import JudgeCache
d=tempfile.mkdtemp()
c=JudgeCache(db_path=os.path.join(d,"j.db")) if "db_path" in JudgeCache.__init__.__code__.co_varnames else JudgeCache()
# evaluation run 1 used judge model M1 (cheap); run 2 switches to judge model M2 (stronger). make_key has no judge-model input.
kA=JudgeCache.make_key("t1","What is 2+2?","The answer is 4",None,None)
c.put(kA,{"score":55,"judge":"M1-cheap"})
kB=JudgeCache.make_key("t1","What is 2+2?","The answer is 4",None,None)
print("run 2 (judge M2) served:", c.get(kB))
