import argparse


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pdfstamp")
    parser.add_argument("pdf")
    parser.add_argument("--text", required=True)
    args = parser.parse_args(argv)
    return args
