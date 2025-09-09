import streamlit as st
import random
from data import get_opponents, get_pokemon_data
from game_mechanics import Pokemon, calculate_damage, opponent_ai_decision

# --- STATE MANAGEMENT & CALLBACKS ---

def initialize_game():
    """Sets up the initial state for the game."""
    st.session_state.page = 'selection'
    st.session_state.all_pokemon_names = sorted(list(get_pokemon_data().keys()))
    st.session_state.opponents = get_opponents()
    st.session_state.battle_log = []

def start_game(selected_names):
    """Callback to start the game after Pokémon selection."""
    if len(selected_names) != 6:
        st.error("Please select exactly 6 Pokémon to form your team.")
        return
    
    st.session_state.player_team_base = [Pokemon(name, level=50) for name in selected_names]
    st.session_state.opponent_index = 0
    st.session_state.page = 'battle'
    setup_new_battle()
    st.rerun()

def setup_new_battle():
    """Heals the player team and prepares the next opponent."""
    st.session_state.player_team = [Pokemon(p.name, p.level) for p in st.session_state.player_team_base]

    opponent_data = st.session_state.opponents[st.session_state.opponent_index]
    st.session_state.current_opponent_data = opponent_data
    st.session_state.opponent_team = [Pokemon(p['name'], p['level']) for p in opponent_data['team']]
    
    st.session_state.player_pokemon_idx = 0
    st.session_state.opponent_pokemon_idx = 0
    st.session_state.battle_log = [f"You are challenged by {opponent_data['title']} {opponent_data['name']}!"]
    st.session_state.turn_action = 'player_turn'

def execute_attack(attacker, defender, move, log):
    """Helper function to execute a single attack and log results."""
    if attacker.is_fainted():
        return

    damage, effectiveness = calculate_damage(attacker, defender, move)
    defender.take_damage(damage)
    log.append(f"{attacker.name} used {move}!")
    if effectiveness > 1: log.append("It's super effective! 💪")
    elif effectiveness < 1 and effectiveness > 0: log.append("It's not very effective... 😒")
    elif effectiveness == 0: log.append(f"It doesn't affect {defender.name}... 🤔")
    if defender.is_fainted():
        log.append(f"{defender.name} fainted!")

def process_turn(player_move):
    """Processes a full turn of battle, incorporating the smarter AI."""
    player_pkmn = st.session_state.player_team[st.session_state.player_pokemon_idx]
    opponent_pkmn = st.session_state.opponent_team[st.session_state.opponent_pokemon_idx]
    log = st.session_state.battle_log

    player_action = {'type': 'attack', 'move': player_move}
    opponent_action = opponent_ai_decision(opponent_pkmn, player_pkmn, st.session_state.opponent_team, st.session_state.opponent_pokemon_idx)

    # Handle opponent switching (priority move)
    if opponent_action['type'] == 'switch':
        old_name = opponent_pkmn.name
        st.session_state.opponent_pokemon_idx = opponent_action['index']
        log.append(f"Opponent withdrew {old_name}!")
        new_pkmn = st.session_state.opponent_team[st.session_state.opponent_pokemon_idx]
        log.append(f"Opponent sent out {new_pkmn.name}!")
        
        # Player's attack hits the new Pokémon
        execute_attack(player_pkmn, new_pkmn, player_action['move'], log)
        check_battle_status()
        st.session_state.turn_action = 'player_turn'
        return

    # If both attack, speed determines order
    actors = [(player_pkmn, player_action, opponent_pkmn), (opponent_pkmn, opponent_action, player_pkmn)]
    if opponent_pkmn.stats['speed'] > player_pkmn.stats['speed']:
        actors.reverse()

    for attacker, action, defender in actors:
        if attacker.is_fainted(): continue
        execute_attack(attacker, defender, action['move'], log)
        if defender.is_fainted():
            check_battle_status()
            return

    st.session_state.turn_action = 'player_turn'

def check_battle_status():
    """Checks if the battle is over or if a switch is needed."""
    player_pkmn = st.session_state.player_team[st.session_state.player_pokemon_idx]
    opponent_pkmn = st.session_state.opponent_team[st.session_state.opponent_pokemon_idx]
    
    if opponent_pkmn.is_fainted():
        next_idx = st.session_state.opponent_pokemon_idx + 1
        # Find the next non-fainted opponent
        while next_idx < len(st.session_state.opponent_team) and st.session_state.opponent_team[next_idx].is_fainted():
            next_idx += 1

        if next_idx >= len(st.session_state.opponent_team):
            st.session_state.turn_action = 'battle_won'
        else:
            st.session_state.opponent_pokemon_idx = next_idx
            st.session_state.battle_log.append(f"Opponent sent out {st.session_state.opponent_team[next_idx].name}!")
            st.session_state.turn_action = 'player_turn'
            
    elif player_pkmn.is_fainted():
        if all(p.is_fainted() for p in st.session_state.player_team):
            st.session_state.page = 'game_over'
        else:
            st.session_state.turn_action = 'force_switch'

def advance_to_next_battle():
    next_opponent_idx = st.session_state.opponent_index + 1
    if next_opponent_idx >= len(st.session_state.opponents):
        st.session_state.page = 'victory'
    else:
        st.session_state.opponent_index = next_opponent_idx
        setup_new_battle()
    st.rerun()

def handle_voluntary_switch(new_idx):
    """Handles the player switching, allowing the opponent an immediate smart attack."""
    st.session_state.player_pokemon_idx = new_idx
    player_pkmn = st.session_state.player_team[new_idx]
    st.session_state.battle_log.append(f"You sent out {player_pkmn.name}!")

    opponent_pkmn = st.session_state.opponent_team[st.session_state.opponent_pokemon_idx]
    if not opponent_pkmn.is_fainted():
        # AI gets a free attack, choosing its best move against the new threat.
        action = opponent_ai_decision(opponent_pkmn, player_pkmn, st.session_state.opponent_team, st.session_state.opponent_pokemon_idx)
        move = action.get('move', random.choice(opponent_pkmn.moves)) # Fallback
        execute_attack(opponent_pkmn, player_pkmn, move, st.session_state.battle_log)

        if player_pkmn.is_fainted():
            check_battle_status()
            st.rerun()
            return

    st.session_state.turn_action = 'player_turn'
    st.rerun()

def handle_forced_switch(new_idx):
    """Handles the mandatory switch when a Pokémon faints."""
    st.session_state.player_pokemon_idx = new_idx
    st.session_state.battle_log.append(f"Go, {st.session_state.player_team[new_idx].name}!")
    st.session_state.turn_action = 'player_turn'
    st.rerun()

