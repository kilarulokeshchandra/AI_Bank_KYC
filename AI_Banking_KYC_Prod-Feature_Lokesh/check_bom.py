import binascii

def main():
    p = 'frontend/package.json'
    with open(p, 'rb') as f:
        b = f.read(3)
    print(binascii.hexlify(b).decode())

if __name__ == '__main__':
    main()
