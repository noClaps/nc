#!/usr/bin/perl
use strict;
use warnings;
use IPC::Open3;
use Symbol qw(gensym);

my ($input, $cmd) = @ARGV;
die "usage: $0 input.html 'command'\n"
    unless $cmd;

local $/;
open my $in, "<", $input or die $!;
my $html = <$in>;
close $in;

$html =~ s{
    (<code\s+data-language=nc\s*>)
    (.*?)
    (</code>)
}{
    my ($open, $body, $close) = ($1, $2, $3);

    my $err = gensym;
    my $pid = open3(my $stdin, my $stdout, $err, $cmd);

    print $stdin $body;
    close $stdin;

    my $result = do { local $/; <$stdout> };
    waitpid($pid, 0);

    $open . $result . $close;
}gsex;

open my $out, ">", $input or die $!;
print $out $html;
close $out;
