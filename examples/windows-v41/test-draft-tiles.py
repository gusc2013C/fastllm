def verify(window=128,block=5):
    for start in (0,1,29,127,128,255,4096,7888):
        for valid in range(1, min(start,window-1)+1):
            width = valid+block-1
            padded = min(((width+64)//64)*64-1, window+block-1)
            assert (width+64)//64 == (padded+64)//64
            for row in range(block):
                x=[i%window for i in range(start-valid,start)] + [window+i for i in range(block) if i!=row]
                assert len(x)==width
                a=[row]+x+[-1]*(padded-width)
                for i in range(((width+64)//64)*64):
                    old = row if not i else x[i-1] if i<=width else -1
                    new = a[i] if i<len(a) else -1
                    assert old==new
    print('PASS: draft gather positions, candidate order and MMA tile count')
verify()
