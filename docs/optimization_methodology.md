# Budget allocation

Maximize summed expected incremental net contribution under one action per eligible subscriber and the integer-cent budget. The no-action choice is always available. Exclude nonpositive net actions and individually unaffordable actions. Eligibility comes from the configured campaign flag after report filters. One customer cannot receive two offers even if flags overlap.

[Allocation code](../retentioniq/retention.py) solves uniform costs exactly by taking the highest net option per customer then the top affordable count. For at most 25 remaining mixed options, dynamic programming keeps the best combination per exact spend after each customer. Larger mixes use a deterministic budget price search.

For any nonnegative price L, the following is an upper bound on the feasible net benefit

    L * budget + sum_i max(0, max_j(net_ij - L * cost_ij))

At each of 48 bisection steps select the highest positive adjusted benefit per customer. Raise the price if over budget. Otherwise retain the feasible solution and lower the price. Fill leftover capacity from untargeted customers by descending net per cent. Report the smallest observed upper bound minus achieved benefit in gap_bound_cents. This is an approximate mixed solution. The bound covers numerical allocation quality under fixed assumptions only.

The no-action baseline has zero incremental outcomes. Risk-first orders by descending score and selects each customer's cheapest positive eligible action, skipping unaffordable entries. Standalone comparisons each receive the full budget separately. Only allocation.csv divides the mixed budget across actions. Risk-first and mixed use identical eligible actions and assumed economics.
