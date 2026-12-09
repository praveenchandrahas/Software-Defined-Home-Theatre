"""Make a Dolby Atmos (Dolby Digital Plus JOC) track for the intro with AWS Elemental MediaConvert, and mux it.

The film's sound is panned to a standard 9.1.6 layout (audio.py --atmos916, the same mix and balance as the room's
own 5.1.2 track), uploaded to your S3 bucket, encoded to DD+ Atmos by MediaConvert, downloaded, and put next to the
picture. Everything it makes in AWS is deleted at the end, except a small IAM role that costs nothing.
It prints what it is doing, the time and the expected cost every few seconds.

usage:  python3 aws_atmos.py [--region ap-south-1] [--video sdht-intro.mkv] [--bitrate 768000] [--keep]
needs:  the AWS CLI v2, set up with `aws configure` (an access key of your own account), ffmpeg, and the intro's
        voice lines in vo/ (./build.sh makes them) so the 9.1.6 master can be built.
Writes: atmos916/ (the master), sdht-intro-atmos.ec3, sdht-intro-atmos.mkv (picture + Atmos + the room's 5.1.2 FLAC)
        and sdht-intro-atmos.mp4 (picture + Atmos only, for a streaming box such as the Fire TV Cube).
Cost:   MediaConvert bills per output minute: about 1.4 min x $0.012 x (0.39 audio only + 0.42 Dolby) = about $0.02,
        if Atmos is billed as "Dolby Audio" (the price page does not say). S3 for a few minutes: well under a cent.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ORDER = ["L", "R", "C", "LFE", "Ls", "Rs", "Lrs", "Rrs", "Lw", "Rw", "Ltf", "Rtf", "Ltm", "Rtm", "Ltr", "Rtr"]
PRICE_MIN = 0.012 * (0.39 + 0.42)                  # US$ per output minute, audio only with the Dolby add-on

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--region", default=None, help="AWS region (default: your aws configure region, else ap-south-1)")
ap.add_argument("--video", default=os.path.join(HERE, "sdht-intro.mkv"), help="file whose picture goes with the Atmos track")
ap.add_argument("--bitrate", type=int, default=768000, choices=[448000, 576000, 640000, 768000, 1024000])
ap.add_argument("--keep", action="store_true", help="keep the S3 bucket and its files (default: delete them)")
ap.add_argument("--with-video", action="store_true", help="send a small picture with the audio (if MediaConvert refuses audio alone)")
a = ap.parse_args()

T0 = time.time()
state = {"step": "starting", "done": False}


def say(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def heartbeat():
    while not state["done"]:
        time.sleep(5)
        if not state["done"]:
            print("    ... %ds elapsed, %s" % (time.time() - T0, state["step"]), flush=True)


def run(cmd, quiet=False, check=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if check and r.returncode:
        print("\n!!! command failed: %s\n%s%s" % (" ".join(cmd[:4]) + " ...", r.stdout[-2000:], r.stderr[-2000:]), flush=True)
        raise SystemExit(1)
    return r


def aws(*args, check=True):
    r = run(["aws", "--region", REGION, "--output", "json"] + list(args), check=check)
    return json.loads(r.stdout) if r.stdout.strip().startswith(("{", "[")) else r


def main():
    global REGION
    threading.Thread(target=heartbeat, daemon=True).start()
    say("1/8 checking the tools and your AWS account")
    for tool in ("aws", "ffmpeg", "ffprobe"):
        if run(["which", tool], check=False).returncode:
            sys.exit("%s is not installed. See the steps in docs/intro.md (Dolby Atmos version)." % tool)
    REGION = a.region or run(["aws", "configure", "get", "region"], check=False).stdout.strip() or "ap-south-1"
    who = aws("sts", "get-caller-identity", check=False)
    if not isinstance(who, dict):
        sys.exit("The AWS CLI has no working credentials. Run `aws configure` with your access key first.")
    acct = who["Account"]
    say("   account %s, region %s, user %s" % (acct, REGION, who["Arn"].split("/")[-1]))
    if not os.path.exists(a.video):
        sys.exit("No picture at %s. Build the intro first (./build.sh) or give --video FILE." % a.video)

    say("2/8 the 9.1.6 master (same mix as the room's track, panned to Dolby's 9.1.6 layout)")
    master = os.path.join(HERE, "atmos916")
    files = [os.path.join(master, "%02d-%s.wav" % (k + 1, n)) for k, n in enumerate(ORDER)]
    if all(os.path.exists(f) for f in files):
        say("   already built in %s (delete it to rebuild)" % master)
    else:
        state["step"] = "building the master (about a minute)"
        r = subprocess.run([sys.executable, os.path.join(HERE, "audio.py"), "--atmos916", master], cwd=HERE)
        if r.returncode:
            sys.exit("Building the master failed (are the voice lines in vo/? ./build.sh makes them).")
    dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", files[0]]).stdout)
    say("   %d mono 24-bit WAVs, %.1f s; expected MediaConvert cost about $%.3f" % (len(files), dur, dur / 60 * PRICE_MIN))

    bucket = "wavefront-atmos-%s-%s" % (acct, REGION)
    say("3/8 S3 bucket %s" % bucket)
    state["step"] = "creating the bucket"
    if run(["aws", "--region", REGION, "s3api", "head-bucket", "--bucket", bucket], check=False).returncode:
        args = ["s3api", "create-bucket", "--bucket", bucket]
        if REGION != "us-east-1":
            args += ["--create-bucket-configuration", "LocationConstraint=%s" % REGION]
        aws(*args)
        say("   created (private; public access is blocked by default)")
    else:
        say("   exists")

    say("4/8 the role MediaConvert uses to read and write that bucket")
    role = "WavefrontMediaConvert"
    got = aws("iam", "get-role", "--role-name", role, check=False)
    if isinstance(got, dict):
        role_arn = got["Role"]["Arn"]
        say("   exists: %s" % role_arn)
    else:
        trust = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Principal": {"Service": "mediaconvert.amazonaws.com"},
                                                          "Action": "sts:AssumeRole"}]}
        role_arn = aws("iam", "create-role", "--role-name", role, "--assume-role-policy-document", json.dumps(trust),
                       "--description", "Lets MediaConvert read and write the wavefront-atmos buckets")["Role"]["Arn"]
        policy = {"Version": "2012-10-17", "Statement": [{"Effect": "Allow", "Action": ["s3:GetObject", "s3:PutObject", "s3:ListBucket"],
                                                           "Resource": ["arn:aws:s3:::wavefront-atmos-*", "arn:aws:s3:::wavefront-atmos-*/*"]}]}
        aws("iam", "put-role-policy", "--role-name", role, "--policy-name", "wavefront-atmos-s3", "--policy-document", json.dumps(policy))
        say("   created %s; waiting 15 s for IAM to see it everywhere" % role_arn)
        state["step"] = "waiting for the new role"
        time.sleep(15)

    say("5/8 uploading the master (about 200 MB)")
    for k, f in enumerate(files):
        state["step"] = "uploading %d/16 (%s)" % (k + 1, os.path.basename(f))
        aws("s3", "cp", "--only-show-errors", f, "s3://%s/in/%s" % (bucket, os.path.basename(f)))
        print("    uploaded %2d/16 %s" % (k + 1, os.path.basename(f)), flush=True)
    picture = None
    if a.with_video:
        picture = os.path.join(master, "picture-small.mp4")
        state["step"] = "making a small picture"
        run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-map", "0:v", "-vf", "scale=640:-2,format=yuv420p", "-c:v", "libx264",
             "-preset", "veryfast", "-crf", "30", picture])
        aws("s3", "cp", "--only-show-errors", picture, "s3://%s/in/picture-small.mp4" % bucket)

    say("6/8 the MediaConvert job: DD+ Atmos (JOC), 9.1.6 input, %d kb/s, no dynamic range compression" % (a.bitrate // 1000))
    ep = aws("mediaconvert", "describe-endpoints", check=False)
    endpoint = ep["Endpoints"][0]["Url"] if isinstance(ep, dict) and ep.get("Endpoints") else None
    selectors = {"Audio Selector %d" % (k + 1): {"ExternalAudioFileInput": "s3://%s/in/%s" % (bucket, os.path.basename(f))}
                 for k, f in enumerate(files)}
    inp = {"FileInput": "s3://%s/in/%s" % (bucket, "picture-small.mp4" if picture else os.path.basename(files[0])),
           "AudioSelectors": selectors, "TimecodeSource": "ZEROBASED",
           "AudioSelectorGroups": {"Atmos": {"AudioSelectorNames": list(selectors)}}}
    if picture:
        inp["VideoSelector"] = {}
    out = {"NameModifier": "-atmos", "ContainerSettings": {"Container": "MP4", "Mp4Settings": {}},
           "AudioDescriptions": [{"AudioSourceName": "Atmos", "CodecSettings": {"Codec": "EAC3_ATMOS", "Eac3AtmosSettings": {
               "Bitrate": a.bitrate, "CodingMode": "CODING_MODE_9_1_6", "BitstreamMode": "COMPLETE_MAIN",
               "DynamicRangeControl": "SPECIFIED", "DynamicRangeCompressionLine": "NONE", "DynamicRangeCompressionRf": "NONE",
               "MeteringMode": "ITU_BS_1770_4", "DialogueIntelligence": "ENABLED", "StereoDownmix": "NOT_INDICATED",
               "SampleRate": 48000}}}]}
    if picture:
        out["VideoDescription"] = {"CodecSettings": {"Codec": "H_264", "H264Settings": {"RateControlMode": "QVBR", "MaxBitrate": 1500000,
                                                                                      "QvbrSettings": {"QvbrQualityLevel": 6}}}}
    job = {"Role": role_arn, "Settings": {"Inputs": [inp], "OutputGroups": [{"Name": "File", "OutputGroupSettings": {
        "Type": "FILE_GROUP_SETTINGS", "FileGroupSettings": {"Destination": "s3://%s/out/intro" % bucket}}, "Outputs": [out]}]}}
    jf = os.path.join(master, "job.json")
    json.dump(job, open(jf, "w"), indent=1)
    extra = ["--endpoint-url", endpoint] if endpoint else []
    created = aws("mediaconvert", "create-job", *extra, "--cli-input-json", "file://" + jf)
    jid = created["Job"]["Id"]
    say("   job %s submitted (settings saved in %s)" % (jid, jf))
    t_job = time.time()
    while True:
        time.sleep(5)
        j = aws("mediaconvert", "get-job", *extra, "--id", jid)["Job"]
        st = j["Status"]
        state["step"] = "job %s, %s%% done" % (st.lower(), j.get("JobPercentComplete", 0))
        print("    job %s, %s%%, %ds" % (st, j.get("JobPercentComplete", 0), time.time() - t_job), flush=True)
        if st in ("COMPLETE", "ERROR", "CANCELED"):
            break
    if st != "COMPLETE":
        print("\n!!! MediaConvert: %s %s" % (j.get("ErrorCode", ""), j.get("ErrorMessage", "")), flush=True)
        if not a.with_video:
            print("    If it says the input has no video, run again with --with-video (a small picture, a cent or two more).")
        cleanup(bucket)
        sys.exit(1)

    say("7/8 downloading and checking the Atmos track")
    got_mp4 = os.path.join(master, "intro-atmos.mp4")
    aws("s3", "cp", "--only-show-errors", "s3://%s/out/intro-atmos.mp4" % bucket, got_mp4)
    ec3 = os.path.join(HERE, "sdht-intro-atmos.ec3")
    run(["ffmpeg", "-v", "error", "-y", "-i", got_mp4, "-map", "0:a:0", "-c", "copy", "-f", "eac3", ec3])
    info = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=codec_name,profile,channels,channel_layout,bit_rate,duration",
                "-of", "default=nw=1", got_mp4]).stdout
    print("    " + info.strip().replace("\n", "\n    "), flush=True)
    if "Atmos" not in info:
        print("    (ffprobe does not name Atmos here; older ffmpeg versions do not report the JOC profile)")

    say("8/8 muxing")
    mkv = os.path.join(HERE, "sdht-intro-atmos.mkv")
    mp4 = os.path.join(HERE, "sdht-intro-atmos.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-i", ec3, "-map", "0:v", "-map", "1:a", "-map", "0:a?", "-c", "copy",
         "-metadata:s:a:0", "title=Dolby Atmos (DD+ JOC), from 9.1.6", "-disposition:a:0", "default",
         "-metadata:s:a:1", "title=5.1.2 for the room (pre-panned FLAC)", "-disposition:a:1", "0",
         "-metadata", "title=Wavefront: a file becomes a room (Atmos)", mkv])
    run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-i", ec3, "-map", "0:v", "-map", "1:a", "-c", "copy", "-tag:v", "hvc1",
         "-movflags", "+faststart", mp4])
    for f in (mkv, mp4):
        say("   %s (%.0f MB)" % (f, os.path.getsize(f) / 1e6))
    cleanup(bucket)
    state["done"] = True
    say("done in %ds. Expected AWS cost about $%.2f (check Billing in the AWS console in a day)." % (time.time() - T0, dur / 60 * PRICE_MIN))
    print("Play sdht-intro-atmos.mp4 on the Fire TV Cube with the Q930F (it should show Dolby Atmos), and the .mkv on the rig.")


def cleanup(bucket):
    if a.keep:
        say("   keeping s3://%s (--keep)" % bucket)
        return
    state["step"] = "deleting the bucket"
    aws("s3", "rm", "--only-show-errors", "--recursive", "s3://%s" % bucket, check=False)
    aws("s3api", "delete-bucket", "--bucket", bucket, check=False)
    say("   deleted s3://%s and everything in it" % bucket)


if __name__ == "__main__":
    try:
        main()
    finally:
        state["done"] = True
