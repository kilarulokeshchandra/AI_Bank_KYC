def main():
    p = 'frontend/package.json'
    with open(p, 'rb') as f:
        b = f.read()
    if b.startswith(b"\xef\xbb\xbf"):
        with open(p, 'wb') as f:
            f.write(b[3:])
        print('BOM removed')
    else:
        print('No BOM present')

if __name__ == '__main__':
    main()
