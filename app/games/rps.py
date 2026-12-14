moves = {'rock': '🪨', 'paper': '📄', 'scissors': '✂️'}

def rps_result(a, b):
    if a == b:
        return 0
    return 1 if (a, b) in [('rock', 'scissors'), ('paper', 'rock'), ('scissors', 'paper')] else 2

def start(r):
    r.state = {'box': {}}

def view(r, u):
    return (r.tr('انتخاب مخفی', 'Choose privately') + r.progress(), [[(v, k) for k, v in moves.items()]])

def move(r, u, a):
    r.check(a in moves)
    if r.collect(u, a):
        box = r.state['box']
        win = rps_result(*(box[i] for i in r.ids))
        r.finish([r.ids[win - 1]] if win else [], ' · '.join((r.players[i] + moves[box[i]] for i in r.ids)))
