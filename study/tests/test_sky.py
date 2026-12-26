"""Statements of the third log against boxes worked out by hand."""
from worth import sky as K

INF = float("inf")


def test_statements():
    R = K.read
    assert R("SELECT TOP 10 p.ra FROM PhotoPrimary p WHERE p.ra BETWEEN 140 AND 141 AND p.dec > 20 AND 21 >= p.dec AND p.r < 17.5 AND p.type = 3") == ("box", {"type": (3, 3), "r": (-INF, 17.5), "dec": (20, 21), "ra": (140, 141)}, 0)
    assert R("select objid from Galaxy where u - g < 0.4 and (g-r) between 0.1 and .3 and flags & 16 = 0")[0::2] == ("box", 1)
    assert R("select objid from Galaxy where u - g < 0.4 and (g-r) between 0.1 and .3")[1] == {"g-r": (0.1, 0.3), "u-g": (-INF, 0.4)}
    k, b, o = R("SELECT TOP 10 p.objid FROM fGetNearbyObjEq(258.25,64.05,3) n, PhotoPrimary p WHERE n.objID=p.objID")
    assert k == "box" and o == 1 and abs(b["dec"][0] - 64.0) < 1e-9 and abs(b["dec"][1] - 64.1) < 1e-9 and 0.22 < b["ra"][1] - b["ra"][0] < 0.24
    k, b, o = R("select p.objid from PhotoObjAll as p join dbo.fGetObjFromRectEq(179.5, -1, 182.3, 1.8) r on p.objID = r.objID where p.modelMag_g - p.modelMag_r > 0.5")
    assert k == "box" and b["ra"] == (179.5, 182.3) and b["dec"] == (-1, 1.8) and b["g-r"] == (0.5, INF)
    assert R("SELECT s.plate FROM PhotoObjAll AS p JOIN SpecObjAll AS s ON p.objID = s.bestObjID WHERE (s.plate=7279 AND s.mjd=57071)") == ("no known limit", None, 3)
    assert R("SELECT s.z, p.ra FROM PhotoObj p, SpecObj s WHERE p.objid = s.bestobjid AND s.z > 0.3 AND p.z < 19") == ("box", {"z": (-INF, 19)}, 2)      # the redshift is not the magnitude z
    assert R("select z from SpecObj where z between 0.1 and 0.2")[0] == "another table"
    assert R("select ra from PhotoObj where ra > 10 or dec < 3") == ("no known limit", None, 1)
    assert R("select ra from PhotoObj where psfMag_r between 20 and 10")[0] == "empty"
    assert R("select ra from PhotoTag where dec >= -1.25 and dec <= 1.25 and type in (3, 6)")[1] == {"type": (3, 6), "dec": (-1.25, 1.25)}
    assert R("this is no statement (")[0] in ("not parsed", "no select")


if __name__ == "__main__":
    test_statements()
    print("PASS test_statements", flush=True)
