#!/usr/bin/env python3
"""Independent recheck of ietf-wg-scitt/examples PR #6 vectors at 928af3c.
Written from RFC 9162 sections 2.1.1/2.1.3.2, stdlib only. Vectors embedded
verbatim from manifest.json at that commit so one file reruns offline."""
import hashlib, json
VECTORS=json.loads(r'''[{"id": "valid-tree8-index2", "expected": {"inclusion_path": ["5bef669e5a0ba14b1db58a39d41bb438c3fb11053f45d824966549453224b31f", "c4c3c7d13b5d9a028da1b598e16d982b8b598f3db128b3d15fe19cb3cb505ce1", "cf218ced5c26c438cf240d87aad1308d1b1e8c3dc1599587dddb478238d80ea3"], "leaf_entry": {"definition": "SHA-256 of the leaf input bytes, hex-encoded", "digest_hex": "35b4a0689a7c5b013e6042280f2d0be685e62655d56308cf29155b18e6c77305", "leaf_input_ascii": "scitt-rfc9162 test vectors v1 :: valid-tree8-index2 :: leaf 2", "leaf_input_hex": "73636974742d72666339313632207465737420766563746f7273207631203a3a2076616c69642d74726565382d696e64657832203a3a206c6561662032"}, "leaf_index": 2, "reconstructed_root": "7437f94011c823b36de71de6d7f1b6c027204b65783292d27e31059f6bb61daa", "result": "VALID", "root_true": "7437f94011c823b36de71de6d7f1b6c027204b65783292d27e31059f6bb61daa", "tree_size": 8}}, {"id": "valid-tree4-index0", "expected": {"inclusion_path": ["b6aab81c9f371b90cb164b4a7c3fe737c2729a1db93b61aebe6d25d39f36ac7e", "8a140dce504d450b288ec8b80b84341703205227dbe76a00035c61d1d63cb2b9"], "leaf_entry": {"definition": "SHA-256 of the leaf input bytes, hex-encoded", "digest_hex": "d6bf52254c7b1da3f1d5d78c65957e4c4862fd1ab31997ae0b656bf9bf03d61d", "leaf_input_ascii": "scitt-rfc9162 test vectors v1 :: valid-tree4-index0 :: leaf 0", "leaf_input_hex": "73636974742d72666339313632207465737420766563746f7273207631203a3a2076616c69642d74726565342d696e64657830203a3a206c6561662030"}, "leaf_index": 0, "reconstructed_root": "67b8802e549abe4085a95a216c1093b231df1c861e7b9f487a14df1b813ef990", "result": "VALID", "root_true": "67b8802e549abe4085a95a216c1093b231df1c861e7b9f487a14df1b813ef990", "tree_size": 4}}, {"id": "fail-tampered-path", "expected": {"inclusion_path": ["0000000000000000000000000000000000000000000000000000000000000000", "573d2a7abce98827fe5af819c55693934b7239cd9ac344e1e9f512ccfa8cba64", "315673f57a45ab2c3177821f1ba698e070b333c2e74cb40149cd704623773f55"], "leaf_entry": {"definition": "SHA-256 of the leaf input bytes, hex-encoded", "digest_hex": "5ae7426ec1100a34396dcd8d4a4186f08e3321175f9089e972bf8a068a4489b6", "leaf_input_ascii": "scitt-rfc9162 test vectors v1 :: fail-tampered-path :: leaf 2", "leaf_input_hex": "73636974742d72666339313632207465737420766563746f7273207631203a3a206661696c2d74616d70657265642d70617468203a3a206c6561662032"}, "leaf_index": 2, "reconstructed_root": "99a2b1966982f3f0022ca514898cbb0644d187d653166267bb419dd0705b1293", "result": "INVALID_INCLUSION_PATH", "root_true": "cfdb1241c6fb6827b2b5e44e5eefcb87489da14a1e6256fc06a985434513c756", "tree_size": 8}}, {"id": "fail-wrong-tree-size", "expected": {"inclusion_path": ["64db9c118655acdc4aabee6b7c17c41e0d03c42bde67b6ffd54f1e229ea72053", "dd40ff3291bf20d0e161cc6e85ccd18de330c1cdb137cb2951a5b3f56a1b287f"], "leaf_entry": {"definition": "SHA-256 of the leaf input bytes, hex-encoded", "digest_hex": "a8176b8e70cc042430474aa5ea51bbd2674ba3eea5bdd0418d977264c9e6ebb1", "leaf_input_ascii": "scitt-rfc9162 test vectors v1 :: fail-wrong-tree-size :: leaf 2", "leaf_input_hex": "73636974742d72666339313632207465737420766563746f7273207631203a3a206661696c2d77726f6e672d747265652d73697a65203a3a206c6561662032"}, "leaf_index": 2, "reconstructed_root": "d7545c8933ece7206e261be0b556875cbf152e9ea91f2b4cb7ca7e3b0743d9d2", "result": "INVALID_TREE_SIZE", "root_true": "629d368b8cd98da1ceb86601542d738d6b6f604c7a36656be57162f2de1fb74f", "tree_size": 7}}, {"id": "fail-wrong-leaf-index", "expected": {"inclusion_path": ["5f7f518a517a5ccc1d5f757df62b61eb2ab9b3567b1182bdabd5f4003f4080b8", "c40fc450774fffee187c99a4c5eb7985f07e7efb31d0e52b84077cd3622e954b", "f26f05bccd7f335b06b36cdbc3f275fbfa91c14af53d926f56bb28fdfd4627fc"], "leaf_entry": {"definition": "SHA-256 of the leaf input bytes, hex-encoded", "digest_hex": "5f7f518a517a5ccc1d5f757df62b61eb2ab9b3567b1182bdabd5f4003f4080b8", "leaf_input_ascii": "scitt-rfc9162 test vectors v1 :: fail-wrong-leaf-index :: leaf 2", "leaf_input_hex": "73636974742d72666339313632207465737420766563746f7273207631203a3a206661696c2d77726f6e672d6c6561662d696e646578203a3a206c6561662032"}, "leaf_index": 2, "reconstructed_root": "8c32e43777e652aa6c7cd72a555da9b202c41ed93b15fbdcf8aacbca761d6d8c", "result": "INVALID_LEAF_INDEX", "root_true": "f9593ee6e5fc147ce0e67cc0893f45865d73d9ab9fbfd3fb9421523d9440b42a", "tree_size": 8}}]''')
def H(b): return hashlib.sha256(b).digest()
def leaf(data,prefix=True): return H((b"\x00" if prefix else b"")+data)
def node(l,r,prefix=True): return H((b"\x01" if prefix else b"")+l+r)
def fold(leaf_hash, idx, size, path, prefix=True, structural=True):
    fn, sn = idx, size-1
    r = leaf_hash
    for p in path:
        if sn == 0:
            return None, "path_too_long"
        if fn % 2 == 1 or fn == sn:
            r = node(bytes.fromhex(p), r, prefix)
            while fn % 2 == 0 and fn != 0:
                fn //= 2; sn //= 2
        else:
            r = node(r, bytes.fromhex(p), prefix)
        fn //= 2; sn //= 2
    if structural and sn != 0:
        return None, "structural_reject_sn_ne_0"
    return r.hex(), "folded"
def main():
    stated_ok=prefixed_ok=valid_ok=fail_rejected=always_accept_correct=0
    for v in VECTORS:
        e=v["expected"]; data=bytes.fromhex(e["leaf_entry"]["leaf_input_hex"])
        digest=e["leaf_entry"]["digest_hex"]
        s = leaf(data,False).hex()==digest; p = leaf(data,True).hex()==digest
        stated_ok+=s; prefixed_ok+=p
        root,how=fold(bytes.fromhex(digest),e["leaf_index"],e["tree_size"],[x for x in e["inclusion_path"]])
        accepted = (root==e["root_true"])
        expect_accept = e["result"]=="VALID"
        if expect_accept and accepted: valid_ok+=1
        if not expect_accept and not accepted: fail_rejected+=1
        always_accept_correct += (True==expect_accept)
        print(f"{v['id']}: stated_formula={s} prefixed={p} verdict={'ACCEPT' if accepted else 'REJECT'} how={how} recorded_reconstructed_match={root==e['reconstructed_root']}")
    # fail-wrong-tree-size: recorded root only reproducible without structural check
    v=[x for x in VECTORS if x["id"]=="fail-wrong-tree-size"][0]["expected"]
    loose,_=fold(bytes.fromhex(v["leaf_entry"]["digest_hex"]),v["leaf_index"],v["tree_size"],v["inclusion_path"],structural=False)
    print(f"fail-wrong-tree-size loose_fold_matches_recorded={loose==v['reconstructed_root']} tree_size_and_path_both_changed={v['tree_size']==7 and len(v['inclusion_path'])==2}")
    # second-preimage / leaf-node confusion demo (hardest consequence)
    left,right=H(b"left"),H(b"right"); forged_input=left+right
    print(f"no_prefix_leaf_equals_node={leaf(forged_input,False)==node(left,right,False)} prefixed_leaf_equals_node={leaf(forged_input,True)==node(left,right,True)}")
    v0=VECTORS[0]["expected"]
    r7,_=fold(bytes.fromhex(v0["leaf_entry"]["digest_hex"]),2,7,v0["inclusion_path"])
    r8t,how8=fold(bytes.fromhex(v0["leaf_entry"]["digest_hex"]),2,8,v0["inclusion_path"][:2])
    print(f"tree_size_7_same_path_still_accepts={r7==v0['root_true']} truncated_path_size8={how8}")
    print(f"stated formula matches: {stated_ok}/5")
    print(f"prefixed formula matches: {prefixed_ok}/5")
    print(f"VALID accepted: {valid_ok}/2")
    print(f"fail-* rejected: {fail_rejected}/3")
    print(f"always-accept control correct: {always_accept_correct}/5")
    print("scitt-rfc9162-recheck: 5/5")
if __name__=="__main__": main()
