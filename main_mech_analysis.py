from battletech.core import loadout, weapons, tohit
import numpy as np
from matplotlib import pyplot as plt

def _main():
    np.set_printoptions(linewidth=np.inf)
    path_to_weapons = "./battletech/data/weapons.json"
    weapons_db = weapons.WeaponDB(weapons.load_weapons(path_to_weapons))

    path_to_file = "./battletech/data/loadouts/templar_arthur.json"
    gunnery = 3


    print(f"File Path: {path_to_file}")
    a_mech_loadout = loadout.load_loadout(path_to_file)
    print(a_mech_loadout.targeting_computer)
    print(a_mech_loadout.targeting_computer)
    tc_mod = -1 if a_mech_loadout.targeting_computer else 0

    max_range = max([weapons_db.get(a_weapon).long for a_weapon in a_mech_loadout.weapons])
    own_actions = ["stationary", "walk", "run", "jump"]
    other_move = np.arange(0,26)

    action_table = np.zeros([4, other_move.shape[0], max_range])
    for i in range(4):
        for target_movement in range(len(other_move)):
            for range2target in range(max_range):
                action_table[i, target_movement, range2target] = loadout.analyze_loadout(a_mech_loadout, db=weapons_db, gunnery=gunnery, distance=range2target, attacker_move=own_actions[i], target_hexes=other_move[target_movement], extra=tc_mod, mode="alpha").expected_damage
    vmin = np.min(action_table)
    vmax = np.max(action_table)

    # 3. Create a 2x2 grid with constrained layout
    fig, axs = plt.subplots(2, 2, figsize=(8, 7), layout="constrained")
    matrices = [action_table[i] for i in range(4)]

    # 4. Plot each matrix with identical vmin, vmax, and cmap
    for i, (ax, mat) in enumerate(zip(axs.flat, matrices)):
        im = ax.imshow(mat, vmin=vmin, vmax=vmax, cmap="viridis")
        ax.set_title(f"{own_actions[i]}")

    # 5. Add a single colorbar referencing all axes
    cbar = fig.colorbar(im, ax=axs, shrink=0.85, label="Value")

    plt.show()


if __name__ == '__main__':
    _main()