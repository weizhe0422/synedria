"""Internal target for the disposable restore drill only."""
if __name__=='__main__':
    import os,sys,vault,runtime
    if len(sys.argv)!=3 or sys.argv[1]!='restore' or os.environ.get('KAIROS_DRILL')!='yes':
        sys.exit('Use ./kairos restore SNAPSHOT')
    os.umask(0o077)
    vault.restore(sys.argv[2])
