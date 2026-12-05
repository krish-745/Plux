from experiments.knowledge_tracing_study.xes3g5m_coldstart.adapter import parse_events


def test_parse_events_drops_padding_and_takes_first_kc(tmp_path):
    train = tmp_path / "train.csv"
    train.write_text(
        "fold,uid,questions,concepts,responses,timestamps,selectmasks\n"
        "1,1,\"10,11,-1,-1\",\"3_4,5,-1,-1\",\"1,0,-1,-1\",\"100,200,-1,-1\",\"1,1,-1,-1\"\n"
        "1,2,\"20,21\",\"7_8,9\",\"1,1\",\"300,400\",\"1,1\"\n"
        "1,2,\"22,-1\",\"7,-1\",\"0,-1\",\"500,-1\",\"1,-1\"\n",
        encoding="utf-8",
    )
    test = tmp_path / "test.csv"
    test.write_text(
        "fold,uid,questions,concepts,responses,timestamps\n"
        "-1,3,\"30,31,32\",\"1_2,1,3\",\"1,0,1\",\"5,6,7\"\n",
        encoding="utf-8",
    )

    ev, info = parse_events(train, test)

    assert ev["uid"].tolist() == [1, 1, 2, 2, 2, 3, 3, 3]
    assert ev["qid"].tolist() == [10, 11, 20, 21, 22, 30, 31, 32]
    # "3_4" keeps the first id only
    assert ev["kc"].tolist() == [3, 5, 7, 9, 7, 1, 1, 3]
    assert ev["correct"].tolist() == [1, 0, 1, 1, 0, 1, 0, 1]
    assert ev["ts"].tolist() == [100, 200, 300, 400, 500, 5, 6, 7]
    # pos counts within each user after padding is dropped
    assert ev["pos"].tolist() == [0, 1, 0, 1, 2, 0, 1, 2]
    assert ev["source"].tolist() == [0, 0, 0, 0, 0, 1, 1, 1]
    assert info["overlap_uids"] == []
    assert info["chunks_train"][2] == 2
