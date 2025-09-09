import math
import random
from data import get_pokemon_data, get_moves, get_type_chart

# --- GAME CLASSES & MECHANICS ---

class Pokemon:
    """Represents a single Pokémon instance with stats calculated for its level."""
    def __init__(self, name, level):
        data = get_pokemon_data()[name]
        self.name = name
        self.level = level
        self.types = data['types']
        self.moves = data['moves']
        self.base_stats = data['stats']
        self.id = data['id']

        self.stats = {
            'hp': math.floor(0.01 * (2 * self.base_stats['hp']) * self.level) + self.level + 10,
            'attack': math.floor(0.01 * (2 * self.base_stats['attack']) * self.level) + 5,
            'defense': math.floor(0.01 * (2 * self.base_stats['defense']) * self.level) + 5,
            'special-attack': math.floor(0.01 * (2 * self.base_stats['special-attack']) * self.level) + 5,
            'special-defense': math.floor(0.01 * (2 * self.base_stats['special-defense']) * self.level) + 5,
            'speed': math.floor(0.01 * (2 * self.base_stats['speed']) * self.level) + 5,
        }
        self.current_hp = self.stats['hp']

    def take_damage(self, damage):
        self.current_hp = max(0, self.current_hp - damage)

    def is_fainted(self):
        return self.current_hp == 0

    def get_sprite_url(self):
        return f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/{self.id}.png"

def calculate_damage(attacker, defender, move):
    """Calculates battle damage based on a simplified formula."""
    move_data = get_moves()[move]
    type_chart = get_type_chart()

    atk_stat = attacker.stats['attack'] if move_data['category'] == 'Physical' else attacker.stats['special-attack']
    def_stat = defender.stats['defense'] if move_data['category'] == 'Physical' else defender.stats['special-defense']

    effectiveness = 1.0
    for target_type in defender.types:
        if move_data['type'] in type_chart and target_type in type_chart[move_data['type']]:
            effectiveness *= type_chart[move_data['type']][target_type]

    stab = 1.5 if move_data['type'] in attacker.types else 1.0
    random_mod = random.uniform(0.85, 1.0)
    
    damage = math.floor(((((2 * attacker.level / 5 + 2) * move_data['power'] * (atk_stat / def_stat)) / 50) + 2) * stab * effectiveness * random_mod)
    return damage, effectiveness

def get_type_effectiveness(move_type, defender_types):
    """Calculates the combined type effectiveness of a move against a defender."""
    type_chart = get_type_chart()
    effectiveness = 1.0
    for target_type in defender_types:
        if move_type in type_chart and target_type in type_chart[move_type]:
            effectiveness *= type_chart[move_type][target_type]
    return effectiveness

def opponent_ai_decision(opponent_pkmn, player_pkmn, opponent_team, current_opponent_idx):
    """
    Advanced AI to decide whether to attack or switch.
    Returns a dictionary representing the chosen action {'type': 'attack'/'switch', ...}.
    """
    # 1. Assess the current matchup
    is_bad_matchup = any(get_type_effectiveness(get_moves()[move]['type'], opponent_pkmn.types) > 1 for move in player_pkmn.moves)
    can_do_decent_damage = any(get_type_effectiveness(get_moves()[move]['type'], player_pkmn.types) >= 1 for move in opponent_pkmn.moves)

    # The AI will try to switch if the matchup is bad and it can't fight back effectively.
    if is_bad_matchup and not can_do_decent_damage:
        best_switch_score = -1
        best_switch_idx = -1

        # 2. Evaluate potential switches from the bench
        for i, p_switch in enumerate(opponent_team):
            if i == current_opponent_idx or p_switch.is_fainted():
                continue

            # Score the potential switch. Higher is better.
            score = 0
            
            # Check resistance to player's attacks.
            player_threat_score = max(get_type_effectiveness(get_moves()[move]['type'], p_switch.types) for move in player_pkmn.moves)
            if player_threat_score < 1: score += 2  # Strong resistance
            elif player_threat_score < 2: score += 1  # Neutral damage
            
            # Check its own offensive potential.
            opponent_threat_score = max(get_type_effectiveness(get_moves()[move]['type'], player_pkmn.types) for move in p_switch.moves)
            if opponent_threat_score > 1: score += 2  # Super-effective
            elif opponent_threat_score >= 1: score += 1  # Normal damage
            
            if score > best_switch_score:
                best_switch_score = score
                best_switch_idx = i
        
        # If a good switch was found
        if best_switch_score >= 3:
            return {'type': 'switch', 'index': best_switch_idx}

    # 3. If not switching, choose the best attacking move
    best_move = random.choice(opponent_pkmn.moves)
    max_score = -1
    for move in opponent_pkmn.moves:
        damage, effectiveness = calculate_damage(opponent_pkmn, player_pkmn, move)
        # Score is based on damage, with a bonus for super-effectiveness.
        score = damage * (1.5 if effectiveness > 1 else 1.0) * (0.5 if effectiveness < 1 else 1.0)
        if score > max_score:
            max_score = score
            best_move = move
            
    return {'type': 'attack', 'move': best_move}

