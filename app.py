import streamlit as st
from ui import (show_selection_screen, show_battle_screen, 
                show_game_over_screen, show_victory_screen)
from callbacks import initialize_game

def main():
    """
    Main function to run the Streamlit app.
    This acts as a router to display the correct page based on the game's state.
    """
    # Initialize game state on first run
    if 'page' not in st.session_state:
        initialize_game()

    # Page router
    page = st.session_state.get('page')
    if page == 'selection':
        show_selection_screen()
    elif page == 'battle':
        show_battle_screen()
    elif page == 'game_over':
        show_game_over_screen()
    elif page == 'victory':
        show_victory_screen()

if __name__ == "__main__":
    main()

