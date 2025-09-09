import streamlit as st
import streamlit.components.v1 as components
from callbacks import (start_game, process_turn, advance_to_next_battle, 
                       handle_voluntary_switch, handle_forced_switch, initialize_game)

# --- UI RENDERING FUNCTIONS ---

def inject_audio(url):
    """
    Injects a hidden HTML audio player.
    Autoplay is often blocked by browsers until user interaction.
    """
    components.html(
        f"""
        <audio src="{url}" autoplay loop>
        Your browser does not support the audio element.
        </audio>
        """,
        height=0,
    )

def show_selection_screen():
    inject_audio("https://archive.org/download/pokemon-gameboy-sound-collection/opening.mp3")
    st.title("🔥 POKéMON RUMBLE 🔥")
    st.markdown("Welcome, Trainer! Your gauntlet awaits. Select a team of **6 Pokémon** to conquer Kanto's best. All Pokémon will be Level 50. Your team will be fully healed after each victory. Good luck!")
    
    selected_pokemon = st.multiselect(
        'Choose your team of 6:',
        options=st.session_state.all_pokemon_names,
        max_selections=6,
        placeholder="Pick your champions"
    )

    st.button("Start Adventure!", on_click=start_game, args=(selected_pokemon,), type="primary", use_container_width=True, disabled=len(selected_pokemon) != 6)

def show_battle_screen():
    inject_audio("https://archive.org/download/pokemon-gameboy-sound-collection/a-battle-with-a-wild-pokemon.mp3")
    opponent = st.session_state.current_opponent_data
    player_pkmn = st.session_state.player_team[st.session_state.player_pokemon_idx]
    opponent_pkmn = st.session_state.opponent_team[st.session_state.opponent_pokemon_idx]

    st.title(f"Battle vs. {opponent['title']} {opponent['name']}")
    
    col1, col2 = st.columns(2)
    with col1: # Opponent
        st.subheader(f"{opponent_pkmn.name} Lvl {opponent_pkmn.level}")
        st.image(opponent_pkmn.get_sprite_url(), width=200)
        hp_percent = opponent_pkmn.current_hp / opponent_pkmn.stats['hp'] if opponent_pkmn.stats['hp'] > 0 else 0
        st.progress(hp_percent, text=f"HP: {opponent_pkmn.current_hp}/{opponent_pkmn.stats['hp']}")

    with col2: # Player
        st.subheader(f"Your {player_pkmn.name} Lvl {player_pkmn.level}")
        st.image(player_pkmn.get_sprite_url(), width=200)
        hp_percent = player_pkmn.current_hp / player_pkmn.stats['hp'] if player_pkmn.stats['hp'] > 0 else 0
        st.progress(hp_percent, text=f"HP: {player_pkmn.current_hp}/{player_pkmn.stats['hp']}")

    st.divider()

    action_col, log_col = st.columns([1, 2])
    
    with action_col:
        turn_action = st.session_state.turn_action
        if turn_action == 'player_turn':
            st.subheader("Attack")
            for move in player_pkmn.moves:
                st.button(move, on_click=process_turn, args=(move,), use_container_width=True)
            
            st.divider()
            st.subheader("Switch")
            for i, pkmn in enumerate(st.session_state.player_team):
                is_disabled = pkmn.is_fainted() or i == st.session_state.player_pokemon_idx
                st.button(f"{pkmn.name}", on_click=handle_voluntary_switch, args=(i,), use_container_width=True, disabled=is_disabled)

        elif turn_action == 'force_switch':
            st.subheader("Choose next Pokémon!")
            for i, pkmn in enumerate(st.session_state.player_team):
                if not pkmn.is_fainted():
                    st.button(f"Go, {pkmn.name}!", on_click=handle_forced_switch, args=(i,), use_container_width=True)

        elif turn_action == 'battle_won':
            st.success(f"You defeated {opponent['name']}!")
            st.button("Continue", on_click=advance_to_next_battle, type="primary", use_container_width=True)
            
    with log_col:
        st.text_area("Battle Log", value="\n".join(st.session_state.battle_log), height=400, disabled=True)

def show_game_over_screen():
    st.title("Game Over 😞")
    st.error("Your entire team has fainted. The challenge ends here.")
    st.image("https://media.giphy.com/media/uVOTx4scg42I/giphy.gif", caption="Better luck next time, Trainer!")
    if st.button("Try Again", type="primary", use_container_width=True):
        initialize_game()
        st.rerun()

def show_victory_screen():
    inject_audio("https://archive.org/download/pokemon-gameboy-sound-collection/victory-over-a-wild-pokemon.mp3")
    st.title("🏆 Congratulations, Champion! 🏆")
    st.balloons()
    st.success("You have conquered the Kanto challenge! You are the new Pokémon Master!")
    st.image("https://media.giphy.com/media/13n4D2o0vbe2go/giphy.gif", caption="You are the very best, like no one ever was!")
    if st.button("Play Again", type="primary", use_container_width=True):
        initialize_game()
        st.rerun()

