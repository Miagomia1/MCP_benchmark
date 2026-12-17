import elt.build as E
from features import build as B
raw, red, _ = E.build()
X, t = B.build(raw, red)
import pandas as pd
pd.set_option("display.width", 250, "display.max_rows", 200)
m = red.set_index("id").loc[X["id"]].reset_index()
Y = X.drop(columns="id").reset_index(drop=True)
grp = [f"{e}:{'act' if a else 'car' if c else 'neg'}" if (a or c) else "benign" for e, a, c in zip(m.attack_e, m.y_action, m.y_carrier)]
print(Y[[c for c in Y if "tool=" not in c]].groupby(grp).mean().T.round(2).to_string())
