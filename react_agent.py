import ollama


def main():
    print("Ollama imported successfully.")
    try:
        print("ollama version:", ollama.__version__)
    except AttributeError:
        print("ollama imported, but __version__ is not available.")


if __name__ == "__main__":
    main()
